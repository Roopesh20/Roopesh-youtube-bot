# Roopesh YouTube bot

Original animated animal stories for Harshith. Zero paid APIs. Prototype: manual rendering first; no automatic public uploads until authorization, quality review, and budget verification.

Target channel: UCWnz2wL4C4fr0H7gcNBaHzg. Keep OAuth credentials out of source control. Rotate the previously exposed client secret. GitHub Actions secret YOUTUBE_TOKEN_JSON must contain an authorized-user credential JSON obtained through the owner's Google OAuth consent, not merely the desktop client ID and secret.

Workflow: manually run Shorts render test; verify the artifact. A separate private upload test requires explicit workflow input and valid OAuth. The uploader verifies the channel and sets made-for-kids. Do not enable daily public uploads before testing and confirming free runner limits. Expand the original story library before scheduling recurring runs.
