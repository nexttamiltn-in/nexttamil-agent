# Next Tamil - daily youth news agent (10 posts / day)

Daily 05:00 IST la GitHub Actions run aagi, andha naal-ku 10 posts create panni **schedule** pannum:

| Time (IST) | Category | Content |
|---|---|---|
| 07:30 | Trending | Google Trends India top search - "ethukku trending?" |
| 09:00 | Buzz | Tamil cinema / OTT / kisukisu / cinema fun facts |
| 10:30 | Tech Drop | New phones, gadgets, Tamil AI news, AI tools |
| 12:00 | Play | Cricket, esports, football/Olympics, sports facts |
| 13:30 | Campus | Relationship, study hacks, career, exam/scholarship news |
| 15:00 | Money Talks | Student money tips, scam alerts, money news, side hustles |
| 16:30 | What's Next | Space/science, amazing facts, future tech, world weird news |
| 18:00 | Decoded | Hidden mobile tips, health myths, how-it-works, mental wellbeing |
| 19:30 | Spotlight | India weird incidents, fashion, design, cooking |
| 23:00 | Decoded (extra) | Sexual-health education (non-explicit) |

Category theriyala / sariyilla na -> **Trending**-la poidum.

## One-time setup
1. GitHub-la **new private repo** create pannunga (eg. `nexttamil-agent`), indha folder-la ulla ella files-um upload pannunga (`.github` folder-um serthu).
2. Repo -> Settings -> Secrets and variables -> Actions -> **Secrets**:
   - `WP_URL` = `https://nexttamil.in`
   - `WP_USER` = WordPress username
   - `WP_APP_PASSWORD` = WordPress -> Users -> Profile -> Application Passwords
   - `GEMINI_API_KEY` = Google AI Studio free key
   Optional **Variables**: `ENABLE_WELLNESS` (true/false), `POST_MODE` (`schedule` or `draft`), `GEMINI_MODELS` (comma list).
3. WordPress: `nexttamil-bridge.zip` plugin install + activate (Rank Math fields save aaga).
4. WordPress -> Users -> Profile: **Display name** and **Biographical info** set pannunga (theme post-la editor name + bio kaattum). Logo: `assets/logo.png`.
5. Actions tab -> "Next Tamil daily posts" -> Run workflow:
   1. `check`   - logins/categories test
   2. `dry_run` - posts publish aagaadhu; previews artifact download panni paarkalam
   3. `live`    - nijama post + schedule

Fail aana slot-ku: Run workflow -> `live` thirumba run pannunga, mudinja slots skip aagum; fail aana mattum create aagum.

## Safety built in
- Sources = headlines only (Google Trends/News); full articles copy aagadhu; 6-word copy-check, 3 retries.
- Death/crime/politics-religion/gambling headlines skip.
- Health/wellness posts-la disclaimer; source credit link; FAQ; internal "இதையும் படிங்க" links.
- Daily real-human spot-check recommended (especially first 2 weeks).
