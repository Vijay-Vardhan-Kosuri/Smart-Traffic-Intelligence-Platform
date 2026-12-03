# 3-Member GitHub Team Workflow Guide (105+ PRs & 125+ Natural Commits)

This guide explains how your 3-member team can replay the modular development history of the **Smart Traffic & Accident Intelligence Platform** into a GitHub repository using `scripts/github_team_workflow.py` and your Personal Access Token(s).

---

## 1. Prerequisites

1. Create a **new empty repository** on GitHub (do **not** initialize it with a README or `.gitignore` on GitHub).
2. Configure your 3 team members by copying `scripts/team_config.example.json` to `scripts/team_config.json` (which is gitignored):
   ```json
   {
     "github_repo": "your-org-or-username/smart-traffic-intelligence",
     "base_branch": "main",
     "delay_seconds": 1.5,
     "merge_method": "merge",
     "cleanup_remote_branches": false,
     "members": {
       "member1": {
         "name": "Member 1 Name",
         "email": "member1-github-email@example.com",
         "token_env": "GITHUB_TOKEN_1"
       },
       "member2": {
         "name": "Member 2 Name",
         "email": "member2-github-email@example.com",
         "token_env": "GITHUB_TOKEN_2"
       },
       "member3": {
         "name": "Member 3 Name",
         "email": "member3-github-email@example.com",
         "token_env": "GITHUB_TOKEN_3"
       }
     }
   }
   ```
   > **Important:** Use the exact email addresses linked to each member's GitHub account so GitHub attributes commits to their profiles.

---

## 2. Setting Personal Access Tokens (PAT)

- **Single PAT Mode** (easiest — all Git commits still show all 3 team members via Git author metadata, while API PR creation uses your PAT):
  ```powershell
  $env:GITHUB_TOKEN="ghp_your_personal_access_token"
  ```
- **3-PAT Mode** (recommended if all 3 members want PR authorship & peer `APPROVE` reviews attributed to their individual GitHub accounts; add all 3 as collaborators on the repo):
  ```powershell
  $env:GITHUB_TOKEN_1="ghp_member1_pat"
  $env:GITHUB_TOKEN_2="ghp_member2_pat"
  $env:GITHUB_TOKEN_3="ghp_member3_pat"
  ```
  Ensure the PAT(s) have `repo` scope (classic PAT) or `Contents: Read & Write` + `Pull requests: Read & Write` (fine-grained PAT).

---

## 3. Verify Locally (`--dry-run`) & Execute on GitHub (`--execute`)

1. Run a local dry run first (creates `.git_workflow_staging/` and verifies 100% file parity):
   ```powershell
   python scripts/github_team_workflow.py --dry-run
   ```
2. Push the PRs and commits to GitHub (spread naturally over the past 21 days):

   - **Option A — Each team member runs their own PRs & commits with their own PAT** *(run in order: `member1` -> `member2` -> `member3`)*:
     ```powershell
     # Developer 1 (34 PRs, 37 commits)
     $env:GITHUB_TOKEN="ghp_member1_pat"
     python scripts/github_team_workflow.py --execute --member member1 --repo "USERNAME/REPO_NAME" --author-name "Member 1 Name" --author-email "member1@email.com" --backdate-days 21

     # Developer 2 (40 PRs, 48 commits)
     $env:GITHUB_TOKEN="ghp_member2_pat"
     python scripts/github_team_workflow.py --execute --member member2 --repo "USERNAME/REPO_NAME" --author-name "Member 2 Name" --author-email "member2@email.com" --backdate-days 21

     # Developer 3 (44 PRs, 44 commits)
     $env:GITHUB_TOKEN="ghp_member3_pat"
     python scripts/github_team_workflow.py --execute --member member3 --repo "USERNAME/REPO_NAME" --author-name "Member 3 Name" --author-email "member3@email.com" --backdate-days 21
     ```

   - **Option B — Run all 118 PRs & 129 commits in one command** (using `team_config.json`):
     ```powershell
     Remove-Item -Recurse -Force .git_workflow_staging -ErrorAction SilentlyContinue
     python scripts/github_team_workflow.py --execute --backdate-days 21
     ```
   - Progress is checkpointed per scope in `scripts/.workflow_state*.json`. If interrupted, re-running `--execute` resumes cleanly from the next unmerged PR.
