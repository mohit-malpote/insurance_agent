import sys
import os
from types import ModuleType
import uuid

# Add project root to sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

# Mock uuid_utils to bypass Windows App Control block in this env
u = ModuleType('uuid_utils')
u.compat = ModuleType('uuid_utils.compat')
u.compat.uuid7 = lambda: uuid.uuid4()
u.uuid7 = u.compat.uuid7
sys.modules['uuid_utils'] = u
sys.modules['uuid_utils.compat'] = u.compat

print("1. Importing components...")
from src.db.neon_client import NeonClient
from src.db.redis_client import RedisManager
from src.chains.retriever import HybridRerankRetriever
from src.chains.generator import RAGGenerator
from src.chains.eli5_summarizer import ELI5Summarizer
from src.chains.comparison_chain import ComparisonChain
from src.chains.recommender_chain import PolicyRecommenderChain

print("2. Initializing RedisManager...")
redis_mgr = RedisManager()
print("3. Initializing NeonClient...")
neon_cli = NeonClient()
print("4. Initializing HybridRerankRetriever...")
retriever = HybridRerankRetriever(neon_client=neon_cli)
print("5. Initializing RAGGenerator...")
generator = RAGGenerator(redis_manager=redis_mgr)
print("6. Initializing ELI5Summarizer...")
eli5 = ELI5Summarizer()
print("7. Initializing ComparisonChain...")
comparer = ComparisonChain()
print("8. Initializing PolicyRecommenderChain...")
recommender = PolicyRecommenderChain()
print("9. Done!")
