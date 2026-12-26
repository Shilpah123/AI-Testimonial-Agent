# AI Testimonial Agent — owner-approved publishing

This version turns the original prototype into a deployable, human-in-the-loop testimonial workflow.

## What it does

1. Anyone can submit feedback through the public form.
2. The API validates basic fields, runs lightweight categorization, and stores each submission as `pending` in Supabase.
3. You review submissions in the private admin page.
4. Only your explicit **Approve & publish** action writes the testimonial to the portfolio repository's `data/testimonials.json`.
5. Rejected and pending submissions are never published.

The original human-authored testimonial text is preserved. The categorizer uses keyword rules; it is not an LLM and does not claim to detect all spam or sensitive information. Human review is the final quality and privacy control.

## Architecture

- Static portfolio / form: GitHub Pages
- API: FastAPI on Render
- Database: Supabase Postgres
- Publishing: GitHub API using a fine-grained personal access token
- Approval: private admin page protected by an API bearer token

## 1. Create Supabase storage

1. Create a project at https://supabase.com/.
2. Open **SQL Editor** and run `supabase/schema.sql`.
3. In Project Settings → API, copy the Project URL and the `service_role` key.
4. Keep the `service_role` key private. It belongs only in Render environment variables.

## 2. Create a GitHub token for publishing

Create a fine-grained personal access token at https://github.com/settings/personal-access-tokens.

- Repository access: only `Shilpah123/shilpah123.github.io`
- Repository permissions: **Contents: Read and write**
- No other permissions are needed.

The token is used only by the backend to update the portfolio JSON after approval. Never put it in HTML, JavaScript, or the public portfolio repository.

Confirm that the portfolio repository contains `data/testimonials.json` and that it contains a JSON array (`[]` if empty).

## 3. Deploy the API to Render

1. Push this project to your `AI-Testimonial-Agent` GitHub repository.
2. In Render, choose **New → Blueprint** and select the repository.
3. Render reads `render.yaml` and creates the web service.
4. Add the requested secret environment variables:
   - `SUPABASE_URL`: Supabase project URL
   - `SUPABASE_SERVICE_ROLE_KEY`: Supabase service_role key
   - `ADMIN_TOKEN`: a long random secret (at least 32 random characters)
   - `GITHUB_TOKEN`: fine-grained token created above
5. Deploy and copy the service URL, e.g. `https://ai-testimonial-agent.onrender.com`.

Render's free service may sleep when idle; the first request after inactivity can take longer. Supabase free-plan limits and availability apply. Review current provider pricing/limits before relying on it for production.

## 4. Configure the HTML pages

In both `frontend/testimonial_form.html` and `frontend/admin.html`, replace:

`https://YOUR-RENDER-SERVICE.onrender.com`

with the actual Render service URL.

Host the public form page on GitHub Pages (or copy its form markup and JavaScript into your portfolio). Keep `admin.html` private: do not link it from the public portfolio. For stronger access control, host the admin page locally or on a private site; the API still requires the admin token.

## 5. Configure the portfolio

The backend publishes approved entries to:

`Shilpah123/shilpah123.github.io` → `data/testimonials.json`

The portfolio's existing JavaScript must read this JSON file and render its entries. If the current portfolio does not yet load that file, add a fetch/render step to the Testimonials section. The current repository for the agent does not contain the portfolio source, so this project cannot safely modify the portfolio layout automatically.

## 6. Run locally

Python 3.11+:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Set environment variables from your shell or a local `.env` loader, then run:

```bash
uvicorn app.main:app --reload
```

API health: `GET /`
Public submission: `POST /submit`
Admin list: `GET /admin/submissions?status_filter=pending`
Approve: `POST /admin/submissions/{id}/approve`
Reject: `POST /admin/submissions/{id}/reject`
Delete: `DELETE /admin/submissions/{id}`

All admin endpoints require `Authorization: Bearer <ADMIN_TOKEN>`.

## Important production notes

- Do not commit secrets or a `.env` file.
- Supabase RLS is enabled with no public table policies. Only the backend service-role key accesses the table.
- Use HTTPS only.
- Keep `ALLOWED_ORIGINS` limited to your actual portfolio origin.
- Add CAPTCHA or an external rate-limiting layer if spam becomes a problem.
- Admin token access is deliberately simple for this first version. A stronger production admin experience would use Supabase Auth or an identity provider with MFA.
- The backend does not email notifications yet. Add an email provider later if desired.
