from neo4j import GraphDatabase
import pandas as pd
import os
import re

# Configuration
from dotenv import load_dotenv
load_dotenv()

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
NEO4J_URI = os.getenv("NEO4J_URI", "neo4j+s://c9c7d8fa.databases.neo4j.io")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "XAEbbzGUViQyjrcxyH2Badsn9oa4RHmKOUt-BZScwE0")
NEO4J_DATABASE = "neo4j"
PROCESSED_DATA_PATH = os.path.join(SCRIPT_DIR, '..', 'data', 'processed')

class Neo4jUploader:
    def __init__(self, uri, user, password, database):
        print(f"Connecting to Neo4j Cloud...")
        self.driver = GraphDatabase.driver(uri, auth=(user, password), connection_timeout=60)
        self.driver.verify_connectivity()
        self.database = database

    def close(self):
        self.driver.close()

    def run_query(self, query, parameters=None):
        with self.driver.session(database=self.database) as session:
            return list(session.run(query, parameters))

    def clean_db(self):
        self.run_query("MATCH (n) DETACH DELETE n")

    def upload_data(self):
        users = pd.read_csv(os.path.join(PROCESSED_DATA_PATH, 'users.csv'))
        resources = pd.read_csv(os.path.join(PROCESSED_DATA_PATH, 'resources.csv'))
        interactions = pd.read_csv(os.path.join(PROCESSED_DATA_PATH, 'interactions.csv'))

        for label, prop in [('User', 'userId'), ('Resource', 'resourceId'), ('Tag', 'name'), ('Goal', 'name')]:
            self.run_query(f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.{prop} IS UNIQUE")

        self.run_query("""
            UNWIND $rows AS row
            MERGE (u:User {userId: row.user_id})
            SET u.experience = row.prior_experience, u.ageGroup = row.age_group
            MERGE (g:Goal {name: row.learning_goal})
            MERGE (u)-[:HAS_GOAL]->(g)
        """, parameters={'rows': users.to_dict('records')})

        self.run_query("""
            UNWIND $rows AS row
            MERGE (r:Resource {resourceId: row.resource_id})
            SET r.title = row.title, r.topic = row.topic
        """, parameters={'rows': resources.to_dict('records')})

        tags_df = resources[['resource_id', 'tags']].dropna()
        tags_df['tags'] = tags_df['tags'].apply(lambda x: [tag.strip() for tag in re.split(r'[;,]', str(x)) if tag.strip()])
        self.run_query("""
            UNWIND $rows AS row
            MERGE (t:Tag {name: row.tags})
            WITH t, row
            MERGE (r:Resource {resourceId: row.resource_id})
            MERGE (r)-[:HAS_TAG]->(t)
        """, parameters={'rows': tags_df.explode('tags').to_dict('records')})

        self.run_query("""
            UNWIND $rows AS row
            MATCH (u:User {userId: row.user_id})
            MATCH (r:Resource {resourceId: row.resource_id})
            WHERE row.rating >= 4
            MERGE (u)-[rel:LIKES]->(r)
            SET rel.rating = row.rating
        """, parameters={'rows': interactions.to_dict('records')})

if __name__ == "__main__":
    uploader = Neo4jUploader(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, NEO4J_DATABASE)
    uploader.clean_db()
    uploader.upload_data()
    uploader.close()