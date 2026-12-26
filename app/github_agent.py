import json
import os
from github import Github

def publish_approved_testimonial(testimonial):
    token = os.environ.get("GITHUB_TOKEN")
    repo_name = os.environ.get("GITHUB_REPOSITORY", "Shilpah123/shilpah123.github.io")
    file_path = os.environ.get("GITHUB_TESTIMONIALS_PATH", "data/testimonials.json")
    if not token:
        raise RuntimeError("GITHUB_TOKEN is not configured.")

    repo = Github(token).get_repo(repo_name)
    try:
        file = repo.get_contents(file_path)
        current = json.loads(file.decoded_content.decode("utf-8"))
        if not isinstance(current, list):
            raise ValueError("The portfolio testimonials file must contain a JSON array.")
        # Avoid duplicate publication if an approval request is retried.
        if not any(
            entry.get("name") == testimonial.get("name")
            and entry.get("testimonial") == testimonial.get("testimonial")
            and entry.get("date") == testimonial.get("date")
            for entry in current
        ):
            current.append(testimonial)
        repo.update_file(
            file.path,
            "Publish approved portfolio testimonial",
            json.dumps(current, ensure_ascii=False, indent=2) + "\n",
            file.sha,
        )
    except Exception as exc:
        # Do not silently create an unexpected path for a missing target.
        from github import UnknownObjectException
        if isinstance(exc, UnknownObjectException):
            raise RuntimeError(
                f"Could not find {file_path} in {repo_name}. Create it as a JSON array first."
            ) from exc
        raise
