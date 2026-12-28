# SmartSpend AI — Release Readiness Notes

## Prepared in this bundle

- Preserved all eight `.env*` files from the supplied archive exactly as received.
- Kept the existing EAS project ID and Android package ID.
- Set the EAS production profile to explicitly use the `production` environment and generate an APK.
- Updated mobile API configuration so a missing production API URL no longer silently falls back to `10.0.2.2`.
- Retained the Render Docker deployment blueprint and updated the release guide to describe its production requirements.
- Kept the public download website's "APK not uploaded yet" fallback. No placeholder APK has been fabricated.

## Not completed (requires the owner's accounts or values)

- Deploying the FastAPI service to Render (requires access to the owner's Git hosting and Render account).
- Provisioning/connecting production Redis.
- Adding production variables to the owner's Expo EAS project.
- Running a new cloud APK build after production variables are set.
- Installing and testing that APK on a physical Android device.
- Uploading the verified APK and publishing the website.

## Current local configuration warning

The preserved mobile `.env` points to a private LAN address, and the preserved web `.env.local` points to localhost. Those are local-development settings, not production endpoints. They were deliberately preserved rather than overwritten. Use the release guide to configure production separately.

## Sensitive archive warning

This ZIP contains the original private environment files. Keep it private. Do not upload it to a public repository or publish it as a public download.
