
import os
from dotenv import load_dotenv
from supabase import create_client, Client

# Load local environment variables
load_dotenv()


def create_supabase_client() -> Client:
    """
    Create a Supabase client using the public anon/publishable key.

    This client will be used with the authenticated user's session.
    Never use the service-role key for normal user operations.
    """

    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_ANON_KEY")

    if not supabase_url:
        raise ValueError("SUPABASE_URL is missing from environment variables.")

    if not supabase_key:
        raise ValueError("SUPABASE_ANON_KEY is missing from environment variables.")

    client = create_client(
        supabase_url,
        supabase_key
    )

    return client
