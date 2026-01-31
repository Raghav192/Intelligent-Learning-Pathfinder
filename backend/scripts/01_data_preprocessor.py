import pandas as pd
import os
import re

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# data_coursera is in the parent folder of scripts/
SOURCE_DATA_PATH = os.path.join(SCRIPT_DIR, '..', 'data_coursera')
# processed data folder
PROCESSED_DATA_PATH = os.path.join(SCRIPT_DIR, '..', 'data', 'processed')
LOG_FILE = os.path.join(PROCESSED_DATA_PATH, 'new_interactions.log.csv')

def infer_difficulty(row):
    text = f"{row['title']} {row['description']}".lower()
    if any(k in text for k in ['advanced', 'deep dive', 'mastery', 'expert', 'specialization']): return 'Advanced'
    if any(k in text for k in ['intermediate', 'applied', 'in-depth']): return 'Intermediate'
    if any(k in text for k in ['introduction', 'basics', 'fundamentals', 'getting started', 'for everybody']): return 'Beginner'
    return 'Intermediate'

FIRST_NAMES = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda", "David", "Elizabeth", "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah", "Christopher", "Karen", "Charles", "Lisa", "Daniel", "Nancy", "Matthew", "Betty", "Anthony", "Sandra", "Mark", "Ashley"]
LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzales", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson"]

def preprocess_data():
    os.makedirs(PROCESSED_DATA_PATH, exist_ok=True)
    all_users, all_resources, all_interactions = [], [], []

    if not os.path.exists(SOURCE_DATA_PATH):
        print(f"Error: Source path '{SOURCE_DATA_PATH}' does not exist.")
        return

    topics_found = [f for f in os.listdir(SOURCE_DATA_PATH) if os.path.isdir(os.path.join(SOURCE_DATA_PATH, f))]
    print(f"Found {len(topics_found)} topic directories to process.")

    for topic in topics_found:
        topic_dir = os.path.join(SOURCE_DATA_PATH, topic)
        try:

            u_path = os.path.join(topic_dir, 'users.csv')
            r_path = os.path.join(topic_dir, 'resources.csv')
            i_path = os.path.join(topic_dir, 'interactions.csv')

            if os.path.exists(u_path) and os.path.exists(r_path) and os.path.exists(i_path):
                users = pd.read_csv(u_path)
                res = pd.read_csv(r_path)
                inter = pd.read_csv(i_path)
                
                if len(users) > 50:
                    users = users.sample(n=50, random_state=42)
                
                users['original_id'] = topic + "_" + users['user_id'].astype(str)
                inter['original_id'] = topic + "_" + inter['user_id'].astype(str)
                users['user_id'] = users['original_id']
                inter['user_id'] = inter['original_id']

                valid_ids = users['user_id'].unique()
                inter = inter[inter['user_id'].isin(valid_ids)]

                # Add topic metadata
                users['topic_interest'] = topic
                res['topic'] = topic
                inter['topic'] = topic
                
                # Assign random names
                import random
                rng = random.Random(topic) # Deterministic for topic
                users['name'] = [f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}" for _ in range(len(users))]
                
                all_users.append(users)
                all_resources.append(res)
                all_interactions.append(inter)
                print(f"  - Consolidated '{topic}': {len(res)} resources.")
            else:
                print(f"  - Warning: Missing files in {topic}")
        except Exception as e:
            print(f"  - Error processing {topic}: {e}")

    if not all_resources:
        print("No data found to process.")
        return

    master_users = pd.concat(all_users, ignore_index=True)
    master_resources = pd.concat(all_resources, ignore_index=True)
    master_interactions = pd.concat(all_interactions, ignore_index=True)

    master_resources.drop_duplicates(subset=['resource_id'], inplace=True, keep='first')
    for col in ['description', 'tags']:
        master_resources[col] = master_resources[col].replace(['Description Not Found', 'Not Found'], '').fillna('')
    
    master_resources['title'] = master_resources['title'].fillna('Untitled')
    master_resources['content_text'] = master_resources['title'] + ' ' + master_resources['description'] + ' ' + master_resources['tags']
    
    # Infer difficulty if not already found in the scraped data
    def get_final_difficulty(row):
        # If the scraper found a specific level, use it
        if 'difficulty' in row and pd.notna(row['difficulty']) and row['difficulty'] != 'Intermediate':
            return row['difficulty']
        # Otherwise, or if it defaulted to Intermediate, try to infer
        return infer_difficulty(row)

    master_resources['difficulty'] = master_resources.apply(get_final_difficulty, axis=1)
    
    def get_final_type(row):
        if 'type' in row and pd.notna(row['type']) and row['type'] != 'Course':
            return row['type']
        return 'Course'
        
    master_resources['type'] = master_resources.apply(get_final_type, axis=1)

    if os.path.exists(LOG_FILE):
        print("Merging user feedback from live logs...")
        new_interactions = pd.read_csv(LOG_FILE)
        master_interactions = pd.concat([master_interactions, new_interactions], ignore_index=True)
    
    # Final Deduplication and Cleanup
    master_interactions.drop_duplicates(subset=['user_id', 'resource_id'], keep='last', inplace=True)
    master_interactions.dropna(subset=['user_id', 'resource_id', 'rating', 'topic'], inplace=True)
    
    # Remove duplicate users across topics (taking first instance)
    master_users.drop_duplicates(subset=['user_id'], inplace=True, keep='first')
    
    # Reassign simple sequential user IDs
    print("Reassigning user IDs to simple format (user_1, user_2, ...)")
    old_to_new_id = {old_id: f"user_{i+1}" for i, old_id in enumerate(master_users['user_id'])}
    master_users['user_id'] = master_users['user_id'].map(old_to_new_id)
    master_interactions['user_id'] = master_interactions['user_id'].map(old_to_new_id)
    # Drop any interactions that don't have a valid user mapping
    master_interactions = master_interactions[master_interactions['user_id'].notna()]

    user_column_order = ['user_id', 'age_group', 'prior_experience', 'learning_goal', 'topic_interest', 'name']
    master_users = master_users[user_column_order]
    
    master_users.to_csv(os.path.join(PROCESSED_DATA_PATH, 'users.csv'), index=False)
    master_resources.to_csv(os.path.join(PROCESSED_DATA_PATH, 'resources.csv'), index=False)
    master_interactions.to_csv(os.path.join(PROCESSED_DATA_PATH, 'interactions.csv'), index=False)
    
    print(f"\nSUCCESS: Processed Data Summary")
    print(f"Total Unified Resources: {len(master_resources)}")
    print(f"Total Unique Users: {len(master_users)}")
    print(f"Total Consolidated Interactions: {len(master_interactions)}")
    print(f"Saved to: {PROCESSED_DATA_PATH}")

if __name__ == "__main__":
    preprocess_data()