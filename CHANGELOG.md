# Changelog

## [0.5.0] - 2026-11-29

<!-- cyinstaller: severity=recommended -->

- Use explicit GitHub/HTTPS/SHA-256 verification without a publisher signing key.
- Ship autonomous portable editions with local profiles and copy-specific updates after relocation.
- Provide Windows offline setup and Linux x64 interface-preview .run/.deb packages without an APT repository.
- Preserve native CyMCPSDK 0.7.5, chat, CLI, protected MCP and saved access choices.
- Keep normal shutdown, startup confirmation and rollback through each local CyInstaller engine.
- Allow cold Gecko profiles time to verify bundled extensions before declaring a startup failure.
- Correct the installation folder to CyUrium while keeping custom locations available; repack 0.5.0 without rebuilding its application binaries. Existing installations keep their location.

## [0.4.1] - 2026-11-26

<!-- cyinstaller: severity=recommended -->

- Delegate application updates, signatures, downloads and rollback to CyInstaller.
- Confirm successful native and Gecko startup before accepting an updated installation.
- Preserve browser profiles, conversations and SDK/MCP access choices during migration.
- Build native CyMCPSDK 0.7.5 from revision 35d2d4f with protected local MCP discovery.

## [0.4.0] - 2026-11-19

- Native desktop browser with Gecko, detached tabs and multiple windows.
- Shared native SDK registry, command-line companion and conversation panel.
