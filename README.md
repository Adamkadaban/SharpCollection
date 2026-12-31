# SharpCollection

Windows C# utilities built from pinned upstream commits. The catalog mirrors the binaries published by [Flangvik's SharpCollection](https://github.com/Flangvik/SharpCollection), with independently maintained build and publication code.

## Safety

Inspect upstream source and build logs before using a binary. Run it only on systems you own or are authorized to assess. A build attestation proves how a file was produced; it does not make the underlying program safe.

## Pipeline

The [workflow](.github/workflows/build.yaml) validates contributor changes, builds each enabled tool on Windows, and uploads the binaries plus `manifest.json` and `SHA256SUMS`. Trusted runs also request native GitHub artifact attestations. After attestation, runs on `main` publish changed binaries from the successful builds and refresh this catalog. A tool that fails to build keeps its published binaries and does not block the others. The schedule runs at 03:00 UTC daily and builds only tools whose tracked upstream branch has changed since the pinned commit. New commits are recorded in `config.yaml` only for tools that built, so a failed tool is retried on the next scheduled run. An upstream repository that cannot be read is skipped with a warning. Pushes to `main` build only tools whose build settings in `config.yaml` changed since the last fully successful push run. Changes to the build scripts alone do not rebuild anything; start a manual run with `publish` enabled to rebuild and publish every tool. Pull requests and normal manual runs build all enabled tools; manual dispatch can also select upstream-change detection.

Published files use the same layout as the reference collection:

```text
NetFramework_4.0_Any/
NetFramework_4.0_x64/
NetFramework_4.0_x86/
NetFramework_4.5_Any/
NetFramework_4.5_x64/
NetFramework_4.5_x86/
NetFramework_4.7_Any/
NetFramework_4.7_x64/
NetFramework_4.7_x86/
```

`Any` is `Any CPU`; `x64` and `x86` are explicit architectures. Some tools target a patch version such as .NET 4.7.2 but are published in the corresponding `4.7` folder. A tool's exact source commit and target settings are in `config.yaml`.

## Verify a binary

```sh
gh attestation verify NetFramework_4.7_Any/Rubeus.exe -R Adamkadaban/SharpCollection
```

This repository is public, so GitHub native attestations are available on current plans. Private or internal repositories require GitHub Enterprise Cloud. Publication is intentionally blocked when attestation fails or a downloaded artifact has no attestation from the same run's commit, or when an artifact does not match the digest reported by its own build job.

## Available builds

The table below is maintained from `config.yaml`. Disabled entries are kept for traceability; their historical binaries are not copied from another collection.

<!-- catalog:start -->
| Binary | Source | 4.0 | 4.5 | 4.7 | Status |
| --- | --- | --- | --- | --- | --- |
| `ADCollector.exe` | [dev-2null/ADCollector](https://github.com/dev-2null/ADCollector) | x64, x86 | x64, x86 | Any, x64, x86 | Configured: Historical folders retain their published names; framework overrides use the minimum supported by the pinned source. |
| `ADCSPwn.exe` | [bats3c/ADCSPwn](https://github.com/bats3c/ADCSPwn) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `ADFSDump.exe` | [mandiant/ADFSDump](https://github.com/mandiant/ADFSDump) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `ADSearch.exe` | [tomcarver16/ADSearch](https://github.com/tomcarver16/ADSearch) |  |  | Any, x64, x86 | Configured |
| `AtYourService.exe` | [mitchmoser/AtYourService](https://github.com/mitchmoser/AtYourService) | x64, x86 | x64, x86 | x64, x86 | Configured |
| `BadAssMacros.exe` | [Inf0secRabbit/BadAssMacros](https://github.com/Inf0secRabbit/BadAssMacros) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `BetterSafetyKatz.exe` | [Flangvik/BetterSafetyKatz](https://github.com/Flangvik/BetterSafetyKatz) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `Certify.exe` | [GhostPack/Certify](https://github.com/GhostPack/Certify) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured: Historical folders retain their published names; framework overrides use the minimum supported by the pinned source. |
| `Crop.exe` | [mdsecactivebreach/Farmer](https://github.com/mdsecactivebreach/Farmer) |  |  | Any, x64, x86 | Unavailable: Upstream repository is unavailable (GitHub 404); the historical Azure build commit is retained, and the published binary is not copied. |
| `DeployPrinterNightmare.exe` | [Flangvik/DeployPrinterNightmare](https://github.com/Flangvik/DeployPrinterNightmare) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `EDD.exe` | [RedSiege/EDD](https://github.com/RedSiege/EDD) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `Farmer.exe` | [mdsecactivebreach/Farmer](https://github.com/mdsecactivebreach/Farmer) |  |  | Any, x64, x86 | Unavailable: Upstream repository is unavailable (GitHub 404); the historical Azure build commit is retained, and the published binary is not copied. |
| `ForgeCert.exe` | [GhostPack/ForgeCert](https://github.com/GhostPack/ForgeCert) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `GMSAPasswordReader.exe` | [rvazarkar/GMSAPasswordReader](https://github.com/rvazarkar/GMSAPasswordReader) |  |  | Any, x64, x86 | Configured |
| `Group3r.exe` | [Group3r/Group3r](https://github.com/Group3r/Group3r) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `Grouper2.exe` | [l0ss/Grouper2](https://github.com/l0ss/Grouper2) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured: Upstream is deprecated; rebuilds use the last source commit before removal. |
| `InternalMonologue.exe` | [eladshamir/Internal-Monologue](https://github.com/eladshamir/Internal-Monologue) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `Inveigh.exe` | [Kevin-Robertson/InveighZero](https://github.com/Kevin-Robertson/InveighZero) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured: Flangvik paused this pipeline; rebuilds use the last source commit before the repository moved. |
| `KrbRelay.exe` | [cube0x0/KrbRelay](https://github.com/cube0x0/KrbRelay) |  |  | Any, x64, x86 | Configured |
| `KrbRelayUp.exe` | [Dec0ne/KrbRelayUp](https://github.com/Dec0ne/KrbRelayUp) |  |  | Any, x64, x86 | Configured |
| `LockLess.exe` | [GhostPack/Lockless](https://github.com/GhostPack/Lockless) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `Moriarty.exe` | [BC-SECURITY/Moriarty](https://github.com/BC-SECURITY/Moriarty) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `PassTheCert.exe` | [AlmondOffSec/PassTheCert](https://github.com/AlmondOffSec/PassTheCert) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `PurpleSharp.exe` | [mvelazc0/PurpleSharp](https://github.com/mvelazc0/PurpleSharp) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `Rubeus.exe` | [GhostPack/Rubeus](https://github.com/GhostPack/Rubeus) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `RunasCs.exe`, `_RunasCs.exe` | [antonioCoco/RunasCs](https://github.com/antonioCoco/RunasCs) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SafetyKatz.exe` | [GhostPack/SafetyKatz](https://github.com/GhostPack/SafetyKatz) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SauronEye.exe` | [vivami/SauronEye](https://github.com/vivami/SauronEye) |  |  | Any, x64, x86 | Configured |
| `scout.exe` | [jaredhaight/scout](https://github.com/jaredhaight/scout) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Unavailable: Upstream repository is unavailable (GitHub 404); the historical Azure build commit is retained, and the published binary is not copied. |
| `SearchOutlook.exe` | [RedLectroid/SearchOutlook](https://github.com/RedLectroid/SearchOutlook) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `Seatbelt.exe` | [GhostPack/Seatbelt](https://github.com/GhostPack/Seatbelt) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `ShadowSpray.exe` | [Dec0ne/ShadowSpray](https://github.com/Dec0ne/ShadowSpray) |  |  | Any, x64, x86 | Configured |
| `Sharp-Killer.exe` | [S1lkys/SharpKiller](https://github.com/S1lkys/SharpKiller) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `Sharp-SMBExec.exe` | [checkymander/Sharp-SMBExec](https://github.com/checkymander/Sharp-SMBExec) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpADWS.exe` | [wh0amitz/SharpADWS](https://github.com/wh0amitz/SharpADWS) |  |  | Any, x64, x86 | Configured |
| `SharpAllowedToAct.exe` | [pkb1s/SharpAllowedToAct](https://github.com/pkb1s/SharpAllowedToAct) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpAppLocker.exe` | [Flangvik/SharpAppLocker](https://github.com/Flangvik/SharpAppLocker) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpBlock.exe` | [CCob/SharpBlock](https://github.com/CCob/SharpBlock) | x64, x86 | x64, x86 |  | Configured |
| `SharpBypassUAC.exe` | [FatRodzianko/SharpBypassUAC](https://github.com/FatRodzianko/SharpBypassUAC) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpChisel.exe` | [shantanu561993/SharpChisel](https://github.com/shantanu561993/SharpChisel) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpChrome.exe` | [GhostPack/SharpDPAPI](https://github.com/GhostPack/SharpDPAPI) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpChromium.exe` | [djhohnstein/SharpChromium](https://github.com/djhohnstein/SharpChromium) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpCloud.exe` | [chrismaddalena/SharpCloud](https://github.com/chrismaddalena/SharpCloud) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpCOM.exe` | [rvrsh3ll/SharpCOM](https://github.com/rvrsh3ll/SharpCOM) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpCookieMonster.exe` | [m0rv4i/SharpCookieMonster](https://github.com/m0rv4i/SharpCookieMonster) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpCrashEventLog.exe` | [slyd0g/SharpCrashEventLog](https://github.com/slyd0g/SharpCrashEventLog) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpDir.exe` | [jnqpblc/SharpDir](https://github.com/jnqpblc/SharpDir) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpDoor.exe` | [infosecn1nja/SharpDoor](https://github.com/infosecn1nja/SharpDoor) | Any, x64, x86 | Any, x64, x86 |  | Configured |
| `SharpDPAPI.exe` | [GhostPack/SharpDPAPI](https://github.com/GhostPack/SharpDPAPI) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpDump.exe` | [GhostPack/SharpDump](https://github.com/GhostPack/SharpDump) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpEDRChecker.exe` | [PwnDexter/SharpEDRChecker](https://github.com/PwnDexter/SharpEDRChecker) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharPersist.exe` | [mandiant/SharPersist](https://github.com/mandiant/SharPersist) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpExec.exe` | [anthemtotheego/SharpExec](https://github.com/anthemtotheego/SharpExec) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `sharpfiles.exe` | [fullmetalcache/SharpFiles](https://github.com/fullmetalcache/SharpFiles) | Any, x64, x86 | Any, x64, x86 |  | Configured |
| `SharpFinder.exe` | [s0lst1c3/SharpFinder](https://github.com/s0lst1c3/SharpFinder) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpGPOAbuse.exe` | [FSecureLABS/SharpGPOAbuse](https://github.com/FSecureLABS/SharpGPOAbuse) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpHandler.exe` | [jfmaes/SharpHandler](https://github.com/jfmaes/SharpHandler) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpHose.exe` | [ustayready/SharpHose](https://github.com/ustayready/SharpHose) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpHound.exe` | [SpecterOps/SharpHound](https://github.com/SpecterOps/SharpHound) |  | Any, x64, x86 | Any, x64, x86 | Configured: .NET 4.5 variants use the archived BloodHoundAD/SharpHound3 source; 4.7 uses the current 2.X branch. |
| `SharpKatz.exe` | [b4rtik/SharpKatz](https://github.com/b4rtik/SharpKatz) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpLAPS.exe` | [swisskyrepo/SharpLAPS](https://github.com/swisskyrepo/SharpLAPS) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpMapExec.exe` | [cube0x0/SharpMapExec](https://github.com/cube0x0/SharpMapExec) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured: Historical folders retain their published names; framework overrides use the minimum supported by the pinned source. |
| `SharpMiniDump.exe` | [b4rtik/SharpMiniDump](https://github.com/b4rtik/SharpMiniDump) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpMove.exe` | [0xthirteen/SharpMove](https://github.com/0xthirteen/SharpMove) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpNamedPipePTH.exe` | [S3cur3Th1sSh1t/SharpNamedPipePTH](https://github.com/S3cur3Th1sSh1t/SharpNamedPipePTH) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpNoPSExec.exe` | [juliourena/SharpNoPSExec](https://github.com/juliourena/SharpNoPSExec) |  |  | Any, x64, x86 | Configured |
| `SharpPrinter.exe` | [rvrsh3ll/SharpPrinter](https://github.com/rvrsh3ll/SharpPrinter) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpRDP.exe` | [0xthirteen/SharpRDP](https://github.com/0xthirteen/SharpRDP) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpReg.exe` | [jnqpblc/SharpReg](https://github.com/jnqpblc/SharpReg) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpSCCM.exe` | [Mayyhem/SharpSCCM](https://github.com/Mayyhem/SharpSCCM) |  |  | Any, x64, x86 | Configured |
| `SharpSCOM.exe` | [breakfix/SharpSCOM](https://github.com/breakfix/SharpSCOM) |  |  | Any, x64, x86 | Configured |
| `SharpSearch.exe` | [djhohnstein/SharpSearch](https://github.com/djhohnstein/SharpSearch) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpSecDump.exe` | [G0ldenGunSec/SharpSecDump](https://github.com/G0ldenGunSec/SharpSecDump) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `sharpshares.exe` | [fullmetalcache/SharpFiles](https://github.com/fullmetalcache/SharpFiles) | Any | Any |  | Configured |
| `SharpShares.exe` | [mitchmoser/SharpShares](https://github.com/mitchmoser/SharpShares) | x64, x86 | x64, x86 | Any, x64, x86 | Configured |
| `SharpSniper.exe` | [HunnicCyber/SharpSniper](https://github.com/HunnicCyber/SharpSniper) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpSphere.exe` | [JamesCooteUK/SharpSphere](https://github.com/JamesCooteUK/SharpSphere) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpSpray.exe` | [jnqpblc/SharpSpray](https://github.com/jnqpblc/SharpSpray) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpSQLPwn.exe` | [lefayjey/SharpSQLPwn](https://github.com/lefayjey/SharpSQLPwn) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpStay.exe` | [0xthirteen/SharpStay](https://github.com/0xthirteen/SharpStay) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpSuccessor.exe` | [logangoins/SharpSuccessor](https://github.com/logangoins/SharpSuccessor) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpSvc.exe` | [jnqpblc/SharpSvc](https://github.com/jnqpblc/SharpSvc) |  |  | Any, x64, x86 | Configured |
| `SharpTask.exe` | [jnqpblc/SharpTask](https://github.com/jnqpblc/SharpTask) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpTokenFinder.exe` | [HuskyHacks/SharpTokenFinder](https://github.com/HuskyHacks/SharpTokenFinder) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpUp.exe` | [GhostPack/SharpUp](https://github.com/GhostPack/SharpUp) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpView.exe` | [tevora-threat/SharpView](https://github.com/tevora-threat/SharpView) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpWebServer.exe` | [mgeeky/SharpWebServer](https://github.com/mgeeky/SharpWebServer) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpWifiGrabber.exe` | [r3nhat/SharpWifiGrabber](https://github.com/r3nhat/SharpWifiGrabber) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpWMI.exe` | [GhostPack/SharpWMI](https://github.com/GhostPack/SharpWMI) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpWSUS.exe` | [nettitude/SharpWSUS](https://github.com/nettitude/SharpWSUS) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SharpZeroLogon.exe` | [nccgroup/nccfsas](https://github.com/nccgroup/nccfsas) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `Shhmon.exe` | [matterpreter/Shhmon](https://github.com/matterpreter/Shhmon) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `Snaffler.exe` | [SnaffCon/Snaffler](https://github.com/SnaffCon/Snaffler) | x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured: Historical folders retain their published names; framework overrides use the minimum supported by the pinned source. |
| `SqlClient.exe` | [RedSiege/SqlClient](https://github.com/RedSiege/SqlClient) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `StandIn.exe` | [FuzzySecurity/StandIn](https://github.com/FuzzySecurity/StandIn) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `StickyNotesExtract.exe` | [V1V1/SharpScribbles](https://github.com/V1V1/SharpScribbles) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `SweetPotato.exe` | [CCob/SweetPotato](https://github.com/CCob/SweetPotato) |  | Any, x64, x86 | Any, x64, x86 | Configured: Historical folders retain their published names; framework overrides use the minimum supported by the pinned source. |
| `ThunderFox.exe` | [V1V1/SharpScribbles](https://github.com/V1V1/SharpScribbles) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `TokenStomp.exe` | [MartinIngesen/TokenStomp](https://github.com/MartinIngesen/TokenStomp) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `TruffleSnout.exe` | [dsnezhkov/TruffleSnout](https://github.com/dsnezhkov/TruffleSnout) |  | Any, x64, x86 | Any, x64, x86 | Configured |
| `Watson.exe` | [rasta-mouse/Watson](https://github.com/rasta-mouse/Watson) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
| `Whisker.exe` | [eladshamir/Whisker](https://github.com/eladshamir/Whisker) |  |  | Any, x64, x86 | Configured |
| `winPEAS.exe` | [peass-ng/PEASS-ng](https://github.com/peass-ng/PEASS-ng) | x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured: Historical folders retain their published names; framework overrides use the minimum supported by the pinned source. |
| `WMIReg.exe` | [airzero24/WMIReg](https://github.com/airzero24/WMIReg) | Any, x64, x86 | Any, x64, x86 | Any, x64, x86 | Configured |
<!-- catalog:end -->

## Contribute

1. Review the upstream project and its license.
2. Add or update an entry in `config.yaml` with an exact 40-character upstream commit, the project or source path, output name, and framework/platform variants.
3. Run the local checks and open a pull request. PRs from other contributors build only after a maintainer approves them, and later commits need a new approval. PR builds cannot publish or request signing credentials.

```sh
uv run --no-project --with-requirements requirements.txt python scripts/build.py validate
uv run --no-project --with-requirements requirements.txt python -m unittest discover -s tests
```

To build a tool locally on Windows with `git`, `msbuild` and `uv` installed:

```sh
uv run --no-project --with-requirements requirements.txt python scripts/build.py build Rubeus --output artifacts
```

Tools normally track their upstream default branch. Set `branch` to track a different branch, or `track: false` to retain a historical commit without polling it.

## Credits

The catalog and folder layout follow [Flangvik's SharpCollection](https://github.com/Flangvik/SharpCollection). Every source link in the catalog points to the upstream project; the authors retain their respective rights and licenses. This repository's build and publication code is independently maintained.
