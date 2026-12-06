# Public presentation deployment

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

This deployment uses a single synthetic Western Bypass Corridor workspace. All visitors share its reviewer identity and can change the demo. Use synthetic documents and field photos. Workspace changes live on the Render instance filesystem and can disappear when it is replaced. The seeded project is recreated on the next project listing.

## Render

Connect the source repository and create a Blueprint with path `render.presentation.yaml`. Set `MARG_ORIGINS` to the exact Cloudflare Pages origin, including HTTPS, without a trailing slash. The Blueprint starts a single Free Docker web service with native document extraction and Poppler. It needs no Supabase keys. Copy its assigned HTTPS origin. Verify `/health` returns mode `local` and `/api/v1/projects` returns the synthetic project without a token.

## Cloudflare Pages

Use root directory `frontend`, build command `npm run build`, and output directory `out`. Set these production build variables and rebuild:

- `NEXT_PUBLIC_PRESENTATION_MODE=1`
- `NEXT_PUBLIC_API_URL=https://<actual-render-service>.onrender.com`

With Direct Upload, set both variables in the local shell before building and upload the generated `frontend/out`. A dashboard variable cannot modify a previously exported bundle.

Open `/projects` in a private window and select Western Bypass Corridor. Open an observation and both source records. For live processing, use the small native files in `fixtures/officer-review`. The initial deployment keeps OCR off.
