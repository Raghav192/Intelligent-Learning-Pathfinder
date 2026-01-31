import pandas as pd
import numpy as np
import pickle
import os
try:
    import shap
except ImportError:
    shap = None
    print("[WARNING] SHAP not found. Explanations will be disabled.")
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
try:
    from neo4j import GraphDatabase, exceptions
except ImportError:
    GraphDatabase = None
    exceptions = None
    print("[WARNING] Neo4j library not found. Graph features disabled.")
from sklearn.metrics.pairwise import linear_kernel
from dotenv import load_dotenv

load_dotenv()

MODELS_PATH = 'src/models/'
DATA_PATH = 'data/processed'

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USER = os.getenv("NEO4J_USER")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

app = FastAPI(title="AI Learning Path API")

# CORS Configuration - Required for frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https://.*\.(vercel)\.app|http://localhost:\d+",  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

artifacts = {}

class RecommendationRequest(BaseModel):
    user_id: Optional[str] = None
    topic_context: str
    n_recommendations: int = 20
    age_group: Optional[str] = None
    prior_experience: Optional[str] = None
    learning_goal: Optional[str] = None

class ResourceInfo(BaseModel):
    resource_id: str
    title: str
    url: str
    score: float
    explanation: Dict[str, float]
    reasoning: str = ""
    step: int
    difficulty: str

class RecommendationResponse(BaseModel):
    user_id: str
    recommendations: List[ResourceInfo]
    profile_summary: Dict[str, str] = {}

class SimilarRequest(BaseModel): resource_id: str; n_similar: int = 5
class SimpleResource(BaseModel): resource_id: str; title: str; url: str
class SimilarResponse(BaseModel): source_resource_id: str; similar_resources: List[SimpleResource]

class FeedbackRequest(BaseModel):
    user_id: str
    resource_id: str
    rating: int

def create_learning_path(df):
    difficulty_map = {'Beginner': 0, 'Intermediate': 1, 'Advanced': 2}
    type_map = {'Article': 0, 'Video': 1, 'Course': 2, 'Project': 3}
    df['difficulty_score'] = df['difficulty'].map(difficulty_map).fillna(1)
    df['type_score'] = df['type'].map(type_map).fillna(2)
    return df.sort_values(by=['score', 'difficulty_score', 'type_score'], ascending=[False, True, True])

@app.on_event("startup")
def load_artifacts():
    print("Loading application artifacts...")
    try:
        artifacts['users'] = pd.read_csv(os.path.join(DATA_PATH, 'users.csv')).set_index('user_id')
        artifacts['resources'] = pd.read_csv(os.path.join(DATA_PATH, 'resources.csv')).set_index('resource_id')
        artifacts['interactions'] = pd.read_csv(os.path.join(DATA_PATH, 'interactions.csv'))
        with open(os.path.join(MODELS_PATH, 'svd_model.pkl'), 'rb') as f: artifacts['svd_model'] = pickle.load(f)
        with open(os.path.join(MODELS_PATH, 'ranker_model.pkl'), 'rb') as f: artifacts['ranker_model'] = pickle.load(f)
        with open(os.path.join(MODELS_PATH, 'feature_columns.pkl'), 'rb') as f: artifacts['feature_columns'] = pickle.load(f)
        with open(os.path.join(MODELS_PATH, 'resource_indices.pkl'), 'rb') as f: artifacts['resource_indices'] = pickle.load(f)
        artifacts['resource_embeddings'] = np.load(os.path.join(MODELS_PATH, 'resource_embeddings.npy'))
        if shap:
            artifacts['explainer'] = shap.TreeExplainer(artifacts['ranker_model'])
        else:
            artifacts['explainer'] = None
        
        if GraphDatabase:
            try:
                driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD), connection_timeout=30)
                driver.verify_connectivity()
                artifacts['neo4j_driver'] = driver
                print("Artifacts loaded and Neo4j connection successful.")
            except Exception as e:
                print(f"[WARNING] Could not connect to Neo4j: {e}. App will run without graph features.")
                artifacts['neo4j_driver'] = None
        else:
             artifacts['neo4j_driver'] = None
    except Exception as e:
        print(f"[FATAL ERROR] A critical artifact failed to load: {e}")
        artifacts['explainer'] = None
    print("Application startup complete.")

@app.on_event("shutdown")
def close_connections():
    if artifacts.get('neo4j_driver'): artifacts['neo4j_driver'].close()

@app.get("/")
def read_root(): return {"message": "Welcome!"}

def format_topic_name(topic_id: str) -> str:
    if not topic_id: return ""
    import re
    # Handle CamelCase and underscores
    s = re.sub(r'([A-Z])', r' \1', topic_id)
    s = s.replace('_', ' ').strip()
    return " ".join([w.capitalize() for w in s.split()])

@app.post("/similar", response_model=SimilarResponse)
def get_similar_resources(request: SimilarRequest):
    if not artifacts.get('resource_indices'): raise HTTPException(503, "Server not ready.")
    idx = artifacts['resource_indices'].get(request.resource_id)
    if idx is None: raise HTTPException(404, "Resource not found.")
    sim_scores = sorted(list(enumerate(linear_kernel(artifacts['resource_embeddings'][idx:idx+1], artifacts['resource_embeddings'])[0])), key=lambda x: x[1], reverse=True)[1:request.n_similar+1]
    similar_df = artifacts['resources'].iloc[[i[0] for i in sim_scores]]
    similar_list = [SimpleResource(resource_id=res_id, title=row['title'], url=row['url']) for res_id, row in similar_df.reset_index().rename(columns={'resource_id':'index'}).iterrows()]
    return SimilarResponse(source_resource_id=request.resource_id, similar_resources=similar_list)

@app.post("/recommend", response_model=RecommendationResponse)
def get_recommendations(request: RecommendationRequest):
    if not artifacts.get('ranker_model'): raise HTTPException(503, "Server not ready.")
    
    topic_id = request.topic_context
    
    if request.user_id is None or request.user_id not in artifacts['users'].index:
        search_experience = request.prior_experience
        if search_experience == 'Expert':
            search_experience = 'Advanced'

        if request.age_group and search_experience:
            similar_users = artifacts['users'][
                (artifacts['users']['age_group'] == request.age_group) &
                (artifacts['users']['prior_experience'] == search_experience) &
                (artifacts['users']['topic_interest'] == topic_id)
            ]
            
            if not similar_users.empty:
                proxy_user_id = similar_users.index[0]
            else:
                similar_users_loose = artifacts['users'][
                    (artifacts['users']['prior_experience'] == search_experience) &
                    (artifacts['users']['topic_interest'] == topic_id)
                ]
                if not similar_users_loose.empty:
                    proxy_user_id = similar_users_loose.index[0]
                else:
                    topic_users = artifacts['users'][artifacts['users']['topic_interest'] == topic_id]
                    proxy_user_id = topic_users.index[0] if not topic_users.empty else artifacts['users'].index[0]
        else:
            topic_users = artifacts['users'][artifacts['users']['topic_interest'] == topic_id]
            proxy_user_id = topic_users.index[0] if not topic_users.empty else artifacts['users'].index[0]
            
        import uuid
        new_user_id = f"user_{str(uuid.uuid4())[:8]}"
        
        new_profile = {
            'name': f"Learner_{new_user_id.split('_')[1]}",
            'age_group': request.age_group or '18-24',
            'prior_experience': request.prior_experience or 'Beginner',
            'learning_goal': request.learning_goal or 'Skill Acquisition',
            'topic_interest': topic_id,
        }
        
        new_user_df = pd.DataFrame([new_profile], index=[new_user_id])
        cols_order = ['age_group', 'prior_experience', 'learning_goal', 'topic_interest', 'name']
        new_user_df = new_user_df[cols_order]
        
        artifacts['users'] = pd.concat([artifacts['users'], new_user_df])
        
        try:
            users_path = os.path.join(DATA_PATH, 'users.csv')
            new_user_df.reset_index().rename(columns={'index': 'user_id'}).to_csv(users_path, mode='a', header=False, index=False)
            print(f"[NEW USER] Registered {new_user_id} (Proxy: {proxy_user_id})")
        except Exception as e:
            print(f"[ERROR] Could not save new user to disk: {e}")

        user_id = new_user_id
        calculation_user_id = proxy_user_id
    else:
        user_id = request.user_id
        calculation_user_id = request.user_id
    
    if user_id not in artifacts['users'].index:
        raise HTTPException(404, f"No suitable user profile found.")
    
    user_entry = artifacts['users'].loc[user_id]
    user_info = user_entry.iloc[0].to_dict() if isinstance(user_entry, pd.DataFrame) else user_entry.to_dict()
    
    real_user_exp = request.prior_experience if request.prior_experience else user_info.get('prior_experience', 'Intermediate')

    profile_summary = {
        "age_group": user_info.get('age_group', 'Unknown'),
        "experience": real_user_exp,
        "goal": user_info.get('learning_goal', 'Unknown'),
        "topic": topic_id
    }
    
    user_inter = artifacts['interactions'][artifacts['interactions']['user_id'] == user_id]
    interacted = user_inter['resource_id'].unique() if not user_inter.empty else []
    
    topic_resources = artifacts['resources'][artifacts['resources']['topic'] == topic_id]
    if topic_resources.empty:
        return RecommendationResponse(user_id=user_id, recommendations=[])

    candidates_in_topic = topic_resources.index.tolist()
    
    graph_candidates = set()
    if artifacts.get('neo4j_driver'):
        try:
            with artifacts['neo4j_driver'].session(database="neo4j") as session:
                result = session.run("MATCH (r:Resource) WHERE r.topic = $topic AND NOT (:User {userId: $userId})-[:LIKES]->(r) RETURN r.resourceId AS resId LIMIT 100", userId=user_id, topic=topic_id)
                graph_candidates = {rec['resId'] for rec in result}
        except Exception as e:
            print(f"[WARNING] Neo4j query skipped: {e}")

    candidate_ids = list((set(candidates_in_topic) | graph_candidates) - set(interacted))
    candidate_ids = [cid for cid in candidate_ids if cid in topic_resources.index]
    
    if not candidate_ids:
        return RecommendationResponse(user_id=user_id, recommendations=[])

    available_df = artifacts['resources'].loc[candidate_ids].copy().reset_index()
    
    rank_df = available_df.copy()
    rank_df['user_id'] = user_id
    rank_df['topic_interest'] = topic_id
    for k, v in user_info.items(): rank_df[k] = v
    
    if request.age_group: rank_df['age_group'] = request.age_group
    if request.prior_experience: rank_df['prior_experience'] = request.prior_experience
    if request.learning_goal: rank_df['learning_goal'] = request.learning_goal
    
    rank_df['topic_match'] = (rank_df['topic'] == rank_df['topic_interest']).astype(int)
    
    # Calculate Experience Alignment (matching training logic)
    exp_map = {'Beginner': 0, 'Intermediate': 1, 'Advanced': 2, 'Expert in another field': 1.5}
    diff_map = {'Beginner': 0, 'Intermediate': 1, 'Advanced': 2}
    rank_df['exp_alignment'] = rank_df.apply(
        lambda x: 1 - abs(exp_map.get(str(x['prior_experience']), 1) - diff_map.get(str(x['difficulty']), 1))/2, 
        axis=1
    )
    
    # Collaborative Filtering Signal
    rank_df['svd_pred'] = rank_df['resource_id'].map(
        lambda x: artifacts['svd_model'].predict(calculation_user_id, x).est
    )
    
    # Prepare Features for Model
    final_features = artifacts.get('feature_columns', [])
    if not final_features:
        # Fallback if artifact is missing or corrupted
        final_features = ['age_group', 'prior_experience', 'learning_goal', 'type', 'difficulty', 'topic_match', 'exp_alignment', 'svd_pred']
    
    # Ensure categorical features are strings (critical for CatBoost)
    cat_cols = ['age_group', 'prior_experience', 'learning_goal', 'type', 'difficulty']
    for col in cat_cols:
        if col in rank_df.columns:
            rank_df[col] = rank_df[col].astype(str)

    X_rank = rank_df[final_features].copy()

    try:
        # Predictive Scoring
        if hasattr(artifacts['ranker_model'], 'predict_proba'):
             raw_scores = artifacts['ranker_model'].predict_proba(X_rank)[:, 1]
        else:
             raw_scores = artifacts['ranker_model'].predict(X_rank)

        rank_df['score'] = raw_scores
        
        user_exp = str(real_user_exp).capitalize()
        user_goal = str(user_info.get('learning_goal', 'Skill Acquisition'))
        
        def get_boost_multiplier(row, user_exp):
            item_diff = str(row['difficulty']).capitalize()
            
            # Map "Expert in another field" to "Expert" for logic consistency
            if "Expert" in user_exp: user_exp = "Expert"
            
            if user_exp == 'Beginner':
                if item_diff == 'Beginner': return 3.5
                elif item_diff == 'Intermediate': return 1.2
                elif item_diff == 'Advanced': return 0.1
            elif user_exp == 'Intermediate':
                if item_diff == 'Intermediate': return 3.5
                elif item_diff == 'Advanced': return 1.5
                elif item_diff == 'Beginner': return 0.8
            elif user_exp == 'Advanced':
                if item_diff == 'Advanced': return 3.5
                elif item_diff == 'Intermediate': return 1.2
                elif item_diff == 'Beginner': return 0.2
            elif user_exp == 'Expert':
                if item_diff == 'Advanced': return 4.0 
                elif item_diff == 'Intermediate': return 0.8
                elif item_diff == 'Beginner': return 0.1
            
            return 1.0

        rank_df['boost_multiplier'] = rank_df.apply(lambda x: get_boost_multiplier(x, user_exp), axis=1)
        # Add a tiny epsilon to the base prob to avoid 0% match confidence
        rank_df['score'] = (rank_df['score'] + 0.05) * rank_df['boost_multiplier']

        max_score = rank_df['score'].max() if len(rank_df) > 0 else 0.0
        
        if max_score > 0.01:
            # Scale to 98% max but ensure a floor for low scores
            scale_factor = 0.98 / max_score
            rank_df['score'] = rank_df['score'] * scale_factor
            rank_df['score'] = rank_df['score'].apply(lambda x: max(0.45, min(0.98, x)))
        else:
            rank_df['score'] = rank_df['boost_multiplier'].apply(lambda x: min(0.95, 0.65 + (x * 0.1)))
            
        target_size = min(request.n_recommendations, len(rank_df))
        
        top_n_df = rank_df.nlargest(target_size, 'score')
        learning_path_df = create_learning_path(top_n_df)
        
        recommendations = []
        sub_X = X_rank.loc[learning_path_df.index]
        
        shap_vals = None
        if artifacts.get('explainer'):
            try:
                shap_vals = artifacts['explainer'].shap_values(sub_X)
                if isinstance(shap_vals, list) and len(shap_vals) > 1: shap_vals = shap_vals[1]
            except Exception as e:
                print(f"SHAP error: {e}")
                shap_vals = None

        for i, (idx, row) in enumerate(learning_path_df.iterrows()):
            top_feats = {}
            reasoning_parts = []
            
            if shap_vals is not None:
                row_pos = learning_path_df.index.get_loc(idx)
                row_shap = pd.Series(shap_vals[row_pos], index=artifacts['feature_columns'])
                top_feats = row_shap[row_shap > 0].nlargest(3).to_dict()
            
            if row['topic_match'] == 1:
                topic_name = format_topic_name(topic_id)
                reasoning_parts.append(f"Direct match for {topic_name}")
            
            if row['difficulty'] == 'Beginner' and real_user_exp == 'Beginner':
                reasoning_parts.append("Foundational material ideal for starting your journey")
            elif row['difficulty'] == 'Intermediate' and real_user_exp in ['Intermediate', 'Advanced']:
                reasoning_parts.append("Builds on your existing knowledge base")
            elif row['difficulty'] == 'Advanced' and real_user_exp in ['Advanced', 'Expert in another field']:
                reasoning_parts.append("Deep dive into advanced concepts")
            
            if row['svd_pred'] > 4.2:
                reasoning_parts.append("A top recommendation among learners with your profile")
            elif row['svd_pred'] > 3.8:
                reasoning_parts.append("Consistently high engagement from the community")
            
            goal = user_info.get('learning_goal', '').lower()
            if 'career' in goal and row['type'] == 'Course':
                reasoning_parts.append("Structured for professional skill acquisition")
            elif 'upskill' in goal and row['type'] in ['Article', 'Video']:
                reasoning_parts.append("High-efficiency resource for rapid upskilling")
            elif 'project' in goal and row['type'] == 'Project':
                reasoning_parts.append("Practical application aligned with your project goals")
            
            reasoning = ". ".join(reasoning_parts) if reasoning_parts else "Hand-selected for your personalized path"
            
            score_value = float(row['score'])
            
            recommendations.append(ResourceInfo(
                resource_id=str(row['resource_id']),
                title=row['title'],
                url=row['url'],
                score=score_value,
                explanation={k.replace('_', ' ').title(): float(v) for k, v in top_feats.items()},
                reasoning=reasoning,
                step=i+1,
                difficulty=row['difficulty']
            ))
        
        print(f"[ENGINE SUCCESS] User: {user_id} | Topic: {topic_id} | Items: {len(recommendations)} | High Score: {learning_path_df['score'].max():.4f}")
        return RecommendationResponse(
            user_id=user_id,
            recommendations=recommendations,
            profile_summary=profile_summary
        )
    except Exception as e:
        print(f"[RECO ERROR] {str(e)}")
        import traceback; traceback.print_exc()
        raise HTTPException(status_code=500, detail="Science Calculation Failure")

@app.get("/topics", response_model=Dict[str, List[str]])
def get_topics():
    if not artifacts.get('resources') is not None:
         raise HTTPException(503, "Server not ready.")
    unique_topics = sorted(artifacts['resources']['topic'].dropna().unique().tolist())
    return {"topics": unique_topics}

@app.post("/feedback")
def submit_feedback(request: FeedbackRequest):
    try:
        interactions_path = os.path.join(DATA_PATH, 'interactions.csv')
        
        new_entry = {
            'user_id': request.user_id,
            'resource_id': request.resource_id,
            'rating': 5 if request.rating > 0 else 1,
            'topic': 'unknown',
            'timestamp': pd.Timestamp.now()
        }
        
        if artifacts.get('resources') is not None and request.resource_id in artifacts['resources'].index:
             new_entry['topic'] = artifacts['resources'].loc[request.resource_id]['topic']

        df = pd.DataFrame([new_entry])
        if not os.path.isfile(interactions_path):
             df.to_csv(interactions_path, index=False)
        else:
             df.to_csv(interactions_path, mode='a', header=False, index=False)

        if artifacts.get('interactions') is not None:
             artifacts['interactions'] = pd.concat([artifacts['interactions'], df], ignore_index=True)
             
        return {"status": "success", "message": "Feedback recorded"}
    except Exception as e:
        print(f"Feedback Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to save feedback")

@app.get("/analytics")
def get_analytics():
    if artifacts.get('interactions') is None or artifacts.get('users') is None:
        raise HTTPException(503, "Server not ready")
        
    interactions = artifacts['interactions']
    users = artifacts['users']
    
    popular_topics = interactions['topic'].value_counts().head(5).to_dict()
    exp_dist = users['prior_experience'].value_counts().to_dict()
    avg_rating_topic = interactions.groupby('topic')['rating'].mean().sort_values(ascending=False).head(5).to_dict()
    
    total_users = len(users)
    total_interactions = len(interactions)
    
    # Top Rated Resources
    top_res_metrics = interactions.groupby('resource_id')['rating'].agg(['mean', 'count']).sort_values(by=['mean', 'count'], ascending=False).head(5)
    top_resources = []
    for res_id, row in top_res_metrics.iterrows():
        title = artifacts['resources'].loc[res_id]['title'] if res_id in artifacts['resources'].index else "Unknown"
        top_resources.append({
            "title": title,
            "rating": float(row['mean']),
            "count": int(row['count'])
        })

    return {
        "popular_topics": popular_topics,
        "experience_distribution": exp_dist,
        "top_rated_topics": avg_rating_topic,
        "top_resources": top_resources,
        "total_users": total_users,
        "total_interactions": total_interactions
    }

class UserProfile(BaseModel):
    user_id: str
    name: str
    age_group: str
    prior_experience: str
    learning_goal: str
    topic_interest: str
    total_interactions: int
    avg_rating: float

class ResourceRating(BaseModel):
    resource_id: str
    title: str
    rating: int
    topic: str
    timestamp: str

class UserProfileResponse(BaseModel):
    profile: UserProfile
    recent_ratings: List[ResourceRating]

@app.get("/users", response_model=List[UserProfile])
def get_all_users():
    if not artifacts.get('users') is not None:
        raise HTTPException(503, "Server not ready.")
    
    users_list = []
    for user_id, user_data in artifacts['users'].iterrows():
        user_interactions = artifacts['interactions'][artifacts['interactions']['user_id'] == user_id]
        raw_name = user_data.get('name')
        display_name = raw_name if isinstance(raw_name, str) and str(raw_name) != 'nan' else user_id
        
        users_list.append(UserProfile(
            user_id=user_id,
            name=display_name,
            age_group=user_data['age_group'],
            prior_experience=user_data['prior_experience'],
            learning_goal=user_data['learning_goal'],
            topic_interest=user_data['topic_interest'],
            total_interactions=len(user_interactions),
            avg_rating=float(user_interactions['rating'].mean()) if len(user_interactions) > 0 else 0.0
        ))
    
    return users_list

@app.get("/users/{user_id}", response_model=UserProfileResponse)
def get_user_profile(user_id: str):
    if user_id not in artifacts['users'].index:
        raise HTTPException(404, f"User '{user_id}' not found.")
    
    user_data = artifacts['users'].loc[user_id]
    user_interactions = artifacts['interactions'][artifacts['interactions']['user_id'] == user_id]
    
    recent_ratings = []
    for _, interaction in user_interactions.head(20).iterrows():
        resource_id = interaction['resource_id']
        if resource_id in artifacts['resources'].index:
            resource = artifacts['resources'].loc[resource_id]
            recent_ratings.append(ResourceRating(
                resource_id=resource_id,
                title=resource['title'],
                rating=int(interaction['rating']),
                topic=interaction['topic'],
                timestamp=interaction.get('timestamp', 'N/A')
            ))
    
    raw_name = user_data.get('name')
    display_name = raw_name if isinstance(raw_name, str) and str(raw_name) != 'nan' else user_id

    profile = UserProfile(
        user_id=user_id,
        name=display_name,
        age_group=user_data['age_group'],
        prior_experience=user_data['prior_experience'],
        learning_goal=user_data['learning_goal'],
        topic_interest=user_data['topic_interest'],
        total_interactions=len(user_interactions),
        avg_rating=float(user_interactions['rating'].mean()) if len(user_interactions) > 0 else 0.0
    )
    
    return UserProfileResponse(profile=profile, recent_ratings=recent_ratings)

@app.get("/resources/{resource_id}/ratings")
def get_resource_ratings(resource_id: str):
    if resource_id not in artifacts['resources'].index:
        raise HTTPException(404, f"Resource '{resource_id}' not found.")
    
    resource_ratings = artifacts['interactions'][artifacts['interactions']['resource_id'] == resource_id]
    
    return {
        "resource_id": resource_id,
        "title": artifacts['resources'].loc[resource_id]['title'],
        "avg_rating": float(resource_ratings['rating'].mean()) if len(resource_ratings) > 0 else 0.0,
        "total_ratings": len(resource_ratings),
        "rating_distribution": resource_ratings['rating'].value_counts().to_dict()
    }

@app.post("/reload")
def reload_data():
    try:
        artifacts['users'] = pd.read_csv(os.path.join(DATA_PATH, 'users.csv')).set_index('user_id')
        artifacts['resources'] = pd.read_csv(os.path.join(DATA_PATH, 'resources.csv')).set_index('resource_id')
        artifacts['interactions'] = pd.read_csv(os.path.join(DATA_PATH, 'interactions.csv'))
        return {"status": "success", "message": "Data reloaded", "users": len(artifacts['users']), "resources": len(artifacts['resources'])}
    except Exception as e:
        raise HTTPException(500, f"Reload failed: {str(e)}")
