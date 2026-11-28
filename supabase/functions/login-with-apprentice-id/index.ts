
import { createClient } from "npm:@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers":
    "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

function jsonResponse(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      ...corsHeaders,
      "Content-Type": "application/json",
    },
  });
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") {
    return new Response("ok", { headers: corsHeaders });
  }

  if (req.method !== "POST") {
    return jsonResponse({ error: "Method not allowed" }, 405);
  }

  try {
    const body = await req.json();

    const apprenticeId = String(body.apprentice_id ?? "")
      .trim()
      .toUpperCase();

    const password = body.password;

    if (!apprenticeId || typeof password !== "string" || !password) {
      return jsonResponse(
        { error: "Apprentice ID and password are required." },
        400,
      );
    }

    const supabaseUrl = Deno.env.get("SUPABASE_URL");
    const anonKey = Deno.env.get("SUPABASE_ANON_KEY");
    const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");

    if (!supabaseUrl || !anonKey || !serviceRoleKey) {
      console.error("Required environment variables are missing.");
      return jsonResponse({ error: "Server configuration error." }, 500);
    }

    const adminClient = createClient(supabaseUrl, serviceRoleKey, {
      auth: {
        persistSession: false,
        autoRefreshToken: false,
      },
    });

    const { data: authUserId, error: lookupError } =
      await adminClient.rpc("lookup_apprentice_auth_id", {
        p_apprentice_code: apprenticeId,
      });

    if (lookupError) {
      console.error("Apprentice lookup failed:", lookupError.message);
      return jsonResponse(
        { error: "Unable to verify login details." },
        500,
      );
    }

    if (!authUserId) {
      return jsonResponse(
        { error: "Invalid Apprentice ID or password." },
        401,
      );
    }

    const { data: userResult, error: userError } =
      await adminClient.auth.admin.getUserById(authUserId);

    if (userError) {
      console.error("Auth user lookup failed:", userError.message);
      return jsonResponse(
        { error: "Unable to verify login details." },
        500,
      );
    }

    const email = userResult.user?.email;

    if (!email) {
      return jsonResponse(
        { error: "Invalid Apprentice ID or password." },
        401,
      );
    }

    const authClient = createClient(supabaseUrl, anonKey, {
      auth: {
        persistSession: false,
        autoRefreshToken: false,
      },
    });

    const { data: loginData, error: loginError } =
      await authClient.auth.signInWithPassword({
        email,
        password,
      });

    if (loginError || !loginData.session) {
      return jsonResponse(
        { error: "Invalid Apprentice ID or password." },
        401,
      );
    }

    return jsonResponse({
      message: "Login successful.",
      access_token: loginData.session.access_token,
      refresh_token: loginData.session.refresh_token,
      expires_at: loginData.session.expires_at,
      user: {
        id: loginData.user.id,
        email: loginData.user.email,
      },
    });
  } catch (error) {
    console.error(
      "LOGIN FUNCTION ERROR:",
      error instanceof Error ? error.message : String(error),
    );

    return jsonResponse(
      { error: "An unexpected server error occurred." },
      500,
    );
  }
});
