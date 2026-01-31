import pandas as pd
import numpy as np
import os

# --- Configuration ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROCESSED_DATA_PATH = os.path.join(SCRIPT_DIR, '..', 'data', 'processed')
OUTPUT_FILE = os.path.join(PROCESSED_DATA_PATH, 'interactions.csv')
USERS_FILE = os.path.join(PROCESSED_DATA_PATH, 'users.csv')
RESOURCES_FILE = os.path.join(PROCESSED_DATA_PATH, 'resources.csv')

def augment_data():
    print("Starting Data Augmentation")
    
    users_df = pd.read_csv(USERS_FILE)
    resources_df = pd.read_csv(RESOURCES_FILE)
    
    all_interactions = []
    
    difficulty_pref = {
        'Beginner': {'Beginner': 0.9, 'Intermediate': 0.4, 'Advanced': 0.1},
        'Intermediate': {'Beginner': 0.3, 'Intermediate': 0.9, 'Advanced': 0.5},
        'Advanced': {'Beginner': 0.1, 'Intermediate': 0.6, 'Advanced': 0.9},
        'Expert in another field': {'Beginner': 0.7, 'Intermediate': 0.8, 'Advanced': 0.3}
    }

    print(f"Generating interactions for {len(users_df)} users across {resources_df['topic'].nunique()} topics...")

    for _, user in users_df.iterrows():
        # Sample candidates from the specific user's topic interest
        topic_resources = resources_df[resources_df['topic'] == user['topic_interest']]
        
        # Also sample some cross-topic resources to allow the model to discover diverse interests
        other_resources = resources_df[resources_df['topic'] != user['topic_interest']]
        
        # Pick 20 from same topic (High Intent), 10 from others (Discovery)
        n_topic = min(20, len(topic_resources))
        n_others = min(10, len(other_resources))
        
        sampled_topic = topic_resources.sample(n_topic, replace=False) if n_topic > 0 else pd.DataFrame()
        sampled_others = other_resources.sample(n_others, replace=False) if n_others > 0 else pd.DataFrame()
        
        candidates = pd.concat([sampled_topic, sampled_others])
        
        for _, res in candidates.iterrows():
            # Base probability of "Liking"
            prob = 0.2
            
            # Topic Match Signal: Strongest influence
            if res['topic'] == user['topic_interest']:
                prob += 0.8  # Boosted from 0.5 to ensure perfect matches are clear winners
            
            # Difficulty Match Signal
            user_exp = user['prior_experience']
            res_diff = res['difficulty']
            prob *= difficulty_pref.get(user_exp, {}).get(res_diff, 0.5)
            
            # Learning Goal Signal (Career Change needs high rigor)
            if user['learning_goal'] == 'Career Change' and ('specialization' in str(res['url']).lower() or 'professional-certificate' in str(res['url']).lower()):
                prob += 0.3
            
            # Add Randomness (Noise) to prevent perfect overfitting
            # This makes the synthetic data more like real humans (unpredictable)
            prob += np.random.uniform(-0.15, 0.15)
            prob = np.clip(prob, 0, 1)
            
            if prob > 0.45:  # Lowered from 0.65 to ensure perfect matches (Topic+Difficulty) are 'Likes'
                rating = np.random.choice([4, 5], p=[0.4, 0.6])
            elif prob > 0.35:
                rating = np.random.choice([3, 4], p=[0.7, 0.3])
            else:
                rating = np.random.choice([1, 2], p=[0.6, 0.4])
            
            all_interactions.append({
                'user_id': user['user_id'],
                'resource_id': res['resource_id'],
                'rating': rating,
                'topic': res['topic'],
                'timestamp': pd.Timestamp.now()
            })

    augmented_df = pd.DataFrame(all_interactions)
    augmented_df.to_csv(OUTPUT_FILE, index=False)
    
    print(f"SUCCESS: Synthetic Pipeline")
    print(f"Total Interactions: {len(augmented_df)}")
    print(f"Engagement Score (Liked %): {(augmented_df['rating'] >= 4).mean():.2%}")
    print(f"File updated: {OUTPUT_FILE}")

if __name__ == "__main__":
    augment_data()
