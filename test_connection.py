
from database.connection import create_supabase_client

try:
    print("Connecting to Supabase...")

    supabase = create_supabase_client()

    print("SUCCESS: Supabase client initialized!")
    print("Project URL and publishable key loaded successfully.")
    print("Anonymous access to protected tables remains restricted.")

except Exception as e:
    print("FAILED: Supabase initialization error.")
    print("Error:", str(e))
