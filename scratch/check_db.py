import os
from supabase import create_client
from dotenv import load_dotenv

load_dotenv('backend/.env')
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase = create_client(url, key)

try:
    # Check outfits table columns
    res = supabase.table("outfits").select("*").limit(1).execute()
    print("Outfits table access successful")
    print("Columns:", res.data[0].keys() if res.data else "No data, but table exists")
except Exception as e:
    print("Error accessing outfits table:", e)
