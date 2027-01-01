# SharpCollection

This is the GitHub Actions version of [Flangvik's SharpCollection](https://github.com/Flangvik/SharpCollection). It follows the original collection's Windows folder layout and builds the C# utilities from pinned upstream commits.

## OpSec

Inspect the upstream source before using a binary. An attestation identifies the workflow that produced a file; it doesn't tell you whether the program is safe to run.

<details>
<summary>Verify a binary's build provenance</summary>

```sh
gh attestation verify NetFramework_4.7_Any/Rubeus.exe -R Adamkadaban/SharpCollection --source-ref refs/heads/main
```

</details>

## GitHub Actions

At 03:00 UTC each day, the [build workflow](https://github.com/Adamkadaban/SharpCollection/actions/workflows/build.yaml) checks the tracked upstream branches. It builds changed tools on Windows and verifies artifact digests and attestations before publication. A failed upstream build keeps its previous binaries and pinned commit so it can be retried.

Pushes to `main` select tools whose build settings changed since the last successful push run. A build-script change alone doesn't select any tools. Manual runs can request a full rebuild or check for upstream changes.

<details>
<summary>Contributing and checking the catalog</summary>

Review the upstream project and its license. Each entry in `config.yaml` lists an exact source commit, project path, output name and framework/platform variants. Tools track their upstream default branch unless `branch` selects another one or `track: false` keeps a historical pin.

Run the local checks before opening a pull request:

```sh
uv run --no-project --with-requirements requirements.txt python scripts/build.py validate
uv run --no-project --with-requirements requirements.txt python -m unittest discover -s tests
```

PR builds cannot publish or request signing credentials. The workflow accepts owner PRs and approved contributor PRs.

</details>

## Available builds

**Legend:** &#10003; configured, &#10007; not configured, **Off** disabled. A check without an architecture means all three: Any CPU, x64 and x86.

Columns refer to the published folders, not necessarily the exact compiler target. For example, `NetFramework_4.7_Any` can contain a .NET 4.7.2 build. Exact targets and source commits are in `config.yaml`.

<!-- catalog:start -->
| Tool | .NET 4.0 | .NET 4.5 | .NET 4.7 |
| --- | :---: | :---: | :---: |
| ADCollector <sup>1</sup> | &#10003; (x64, x86) | &#10003; (x64, x86) | &#10003; |
| ADCSPwn | &#10003; | &#10003; | &#10003; |
| ADFSDump | &#10003; | &#10003; | &#10003; |
| ADSearch | &#10007; | &#10007; | &#10003; |
| AtYourService | &#10003; (x64, x86) | &#10003; (x64, x86) | &#10003; (x64, x86) |
| BadAssMacros | &#10007; | &#10003; | &#10003; |
| BetterSafetyKatz | &#10003; | &#10003; | &#10003; |
| Certify <sup>1</sup> | &#10003; | &#10003; | &#10003; |
| Crop <sup>2</sup> | &#10007; | &#10007; | Off |
| DeployPrinterNightmare | &#10003; | &#10003; | &#10003; |
| EDD | &#10003; | &#10003; | &#10003; |
| Farmer <sup>2</sup> | &#10007; | &#10007; | Off |
| ForgeCert | &#10007; | &#10003; | &#10003; |
| GMSAPasswordReader | &#10007; | &#10007; | &#10003; |
| Group3r | &#10007; | &#10003; | &#10003; |
| Grouper2 <sup>3</sup> | &#10003; | &#10003; | &#10003; |
| Internal-Monologue | &#10003; | &#10003; | &#10003; |
| Inveigh <sup>4</sup> | &#10003; | &#10003; | &#10003; |
| KrbRelay | &#10007; | &#10007; | &#10003; |
| KrbRelayUp | &#10007; | &#10007; | &#10003; |
| LockLess | &#10003; | &#10003; | &#10003; |
| Moriarty | &#10007; | &#10003; | &#10003; |
| PassTheCert | &#10003; | &#10003; | &#10003; |
| PurpleSharp | &#10007; | &#10003; | &#10003; |
| Rubeus | &#10003; | &#10003; | &#10003; |
| RunasCs | &#10003; | &#10003; | &#10003; |
| SafetyKatz | &#10003; | &#10003; | &#10003; |
| SauronEye | &#10007; | &#10007; | &#10003; |
| Scout <sup>2</sup> | Off | Off | Off |
| SearchOutlook | &#10003; | &#10003; | &#10003; |
| Seatbelt | &#10003; | &#10003; | &#10003; |
| ShadowSpray | &#10007; | &#10007; | &#10003; |
| Sharp-Killer | &#10007; | &#10003; | &#10003; |
| Sharp-SMBExec | &#10003; | &#10003; | &#10003; |
| SharpADWS | &#10007; | &#10007; | &#10003; |
| SharpAllowedToAct | &#10003; | &#10003; | &#10003; |
| SharpAppLocker | &#10007; | &#10003; | &#10003; |
| SharpBlock | &#10003; (x64, x86) | &#10003; (x64, x86) | &#10007; |
| SharpBypassUAC | &#10003; | &#10003; | &#10003; |
| SharpChisel | &#10003; | &#10003; | &#10003; |
| SharpChrome | &#10003; | &#10003; | &#10003; |
| SharpChromium | &#10003; | &#10003; | &#10003; |
| SharpCloud | &#10003; | &#10003; | &#10003; |
| SharpCOM | &#10003; | &#10003; | &#10003; |
| SharpCookieMonster | &#10003; | &#10003; | &#10003; |
| SharpCrashEventLog | &#10003; | &#10003; | &#10003; |
| SharpDir | &#10003; | &#10003; | &#10003; |
| SharpDoor | &#10003; | &#10003; | &#10007; |
| SharpDPAPI | &#10003; | &#10003; | &#10003; |
| SharpDump | &#10003; | &#10003; | &#10003; |
| SharpEDRChecker | &#10003; | &#10003; | &#10003; |
| SharPersist | &#10003; | &#10003; | &#10003; |
| SharpExec | &#10003; | &#10003; | &#10003; |
| SharpFiles | &#10003; | &#10003; | &#10007; |
| SharpFinder | &#10003; | &#10003; | &#10003; |
| SharpGPOAbuse | &#10003; | &#10003; | &#10003; |
| SharpHandler | &#10003; | &#10003; | &#10003; |
| SharpHose | &#10007; | &#10003; | &#10003; |
| SharpHound <sup>5</sup> | &#10007; | &#10003; | &#10003; |
| SharpKatz | &#10003; | &#10003; | &#10003; |
| SharpLAPS | &#10003; | &#10003; | &#10003; |
| SharpMapExec <sup>1</sup> | &#10003; | &#10003; | &#10003; |
| SharpMiniDump | &#10003; | &#10003; | &#10003; |
| SharpMove | &#10003; | &#10003; | &#10003; |
| SharpNamedPipePTH | &#10003; | &#10003; | &#10003; |
| SharpNoPSExec | &#10007; | &#10007; | &#10003; |
| SharpPrinter | &#10007; | &#10003; | &#10003; |
| SharpRDP | &#10007; | &#10003; | &#10003; |
| SharpReg | &#10003; | &#10003; | &#10003; |
| SharpSCCM | &#10007; | &#10007; | &#10003; |
| SharpSCOM | &#10007; | &#10007; | &#10003; |
| SharpSearch | &#10003; | &#10003; | &#10003; |
| SharpSecDump | &#10003; | &#10003; | &#10003; |
| SharpSharesLegacy | &#10003; (Any) | &#10003; (Any) | &#10007; |
| SharpShares | &#10003; (x64, x86) | &#10003; (x64, x86) | &#10003; |
| SharpSniper | &#10003; | &#10003; | &#10003; |
| SharpSphere | &#10007; | &#10003; | &#10003; |
| SharpSpray | &#10003; | &#10003; | &#10003; |
| SharpSQLPwn | &#10003; | &#10003; | &#10003; |
| SharpStay | &#10003; | &#10003; | &#10003; |
| SharpSuccessor | &#10003; | &#10003; | &#10003; |
| SharpSvc | &#10007; | &#10007; | &#10003; |
| SharpTask | &#10003; | &#10003; | &#10003; |
| SharpTokenFinder | &#10007; | &#10003; | &#10003; |
| SharpUp | &#10003; | &#10003; | &#10003; |
| SharpView | &#10007; | &#10003; | &#10003; |
| SharpWebServer | &#10003; | &#10003; | &#10003; |
| SharpWifiGrabber | &#10003; | &#10003; | &#10003; |
| SharpWMI | &#10003; | &#10003; | &#10003; |
| SharpWSUS | &#10003; | &#10003; | &#10003; |
| SharpZeroLogon | &#10003; | &#10003; | &#10003; |
| Shhmon | &#10003; | &#10003; | &#10003; |
| Snaffler <sup>1</sup> | &#10003; (x64, x86) | &#10003; | &#10003; |
| SqlClient | &#10003; | &#10003; | &#10003; |
| StandIn | &#10003; | &#10003; | &#10003; |
| StickyNotesExtract | &#10003; | &#10003; | &#10003; |
| SweetPotato <sup>1</sup> | &#10007; | &#10003; | &#10003; |
| ThunderFox | &#10003; | &#10003; | &#10003; |
| TokenStomp | &#10003; | &#10003; | &#10003; |
| TruffleSnout | &#10007; | &#10003; | &#10003; |
| Watson | &#10003; | &#10003; | &#10003; |
| Whisker | &#10007; | &#10007; | &#10003; |
| winPEAS <sup>1</sup> | &#10003; (x64, x86) | &#10003; | &#10003; |
| WMIReg | &#10003; | &#10003; | &#10003; |

### Footnotes

1. Historical folders retain their published names; framework overrides use the minimum supported by the pinned source.
2. Upstream repository is unavailable (GitHub 404); the historical Azure build commit is retained, and the published binary is not copied.
3. Upstream is deprecated; rebuilds use the last source commit before removal.
4. Flangvik paused this pipeline; rebuilds use the last source commit before the repository moved.
5. .NET 4.5 variants use the archived BloodHoundAD/SharpHound3 source; 4.7 uses the current 2.X branch.

## Sources / Credits

Upstream repositories and filenames from `config.yaml`, including historical names and aliases:

- [dev-2null/ADCollector](https://github.com/dev-2null/ADCollector): `ADCollector.exe`
- [bats3c/ADCSPwn](https://github.com/bats3c/ADCSPwn): `ADCSPwn.exe`
- [mandiant/ADFSDump](https://github.com/mandiant/ADFSDump): `ADFSDump.exe`
- [tomcarver16/ADSearch](https://github.com/tomcarver16/ADSearch): `ADSearch.exe`
- [mitchmoser/AtYourService](https://github.com/mitchmoser/AtYourService): `AtYourService.exe`
- [Inf0secRabbit/BadAssMacros](https://github.com/Inf0secRabbit/BadAssMacros): `BadAssMacros.exe`
- [Flangvik/BetterSafetyKatz](https://github.com/Flangvik/BetterSafetyKatz): `BetterSafetyKatz.exe`
- [GhostPack/Certify](https://github.com/GhostPack/Certify): `Certify.exe`
- [mdsecactivebreach/Farmer](https://github.com/mdsecactivebreach/Farmer): `Crop.exe`
- [Flangvik/DeployPrinterNightmare](https://github.com/Flangvik/DeployPrinterNightmare): `DeployPrinterNightmare.exe`
- [RedSiege/EDD](https://github.com/RedSiege/EDD): `EDD.exe`
- [mdsecactivebreach/Farmer](https://github.com/mdsecactivebreach/Farmer): `Farmer.exe`
- [GhostPack/ForgeCert](https://github.com/GhostPack/ForgeCert): `ForgeCert.exe`
- [rvazarkar/GMSAPasswordReader](https://github.com/rvazarkar/GMSAPasswordReader): `GMSAPasswordReader.exe`
- [Group3r/Group3r](https://github.com/Group3r/Group3r): `Group3r.exe`
- [l0ss/Grouper2](https://github.com/l0ss/Grouper2): `Grouper2.exe`
- [eladshamir/Internal-Monologue](https://github.com/eladshamir/Internal-Monologue): `InternalMonologue.exe`
- [Kevin-Robertson/InveighZero](https://github.com/Kevin-Robertson/InveighZero): `Inveigh.exe`
- [cube0x0/KrbRelay](https://github.com/cube0x0/KrbRelay): `KrbRelay.exe`
- [Dec0ne/KrbRelayUp](https://github.com/Dec0ne/KrbRelayUp): `KrbRelayUp.exe`
- [GhostPack/Lockless](https://github.com/GhostPack/Lockless): `LockLess.exe`
- [BC-SECURITY/Moriarty](https://github.com/BC-SECURITY/Moriarty): `Moriarty.exe`
- [AlmondOffSec/PassTheCert](https://github.com/AlmondOffSec/PassTheCert): `PassTheCert.exe`
- [mvelazc0/PurpleSharp](https://github.com/mvelazc0/PurpleSharp): `PurpleSharp.exe`
- [GhostPack/Rubeus](https://github.com/GhostPack/Rubeus): `Rubeus.exe`
- [antonioCoco/RunasCs](https://github.com/antonioCoco/RunasCs): `RunasCs.exe`, `_RunasCs.exe`
- [GhostPack/SafetyKatz](https://github.com/GhostPack/SafetyKatz): `SafetyKatz.exe`
- [vivami/SauronEye](https://github.com/vivami/SauronEye): `SauronEye.exe`
- [jaredhaight/scout](https://github.com/jaredhaight/scout): `scout.exe`
- [RedLectroid/SearchOutlook](https://github.com/RedLectroid/SearchOutlook): `SearchOutlook.exe`
- [GhostPack/Seatbelt](https://github.com/GhostPack/Seatbelt): `Seatbelt.exe`
- [Dec0ne/ShadowSpray](https://github.com/Dec0ne/ShadowSpray): `ShadowSpray.exe`
- [S1lkys/SharpKiller](https://github.com/S1lkys/SharpKiller): `Sharp-Killer.exe`
- [checkymander/Sharp-SMBExec](https://github.com/checkymander/Sharp-SMBExec): `Sharp-SMBExec.exe`
- [wh0amitz/SharpADWS](https://github.com/wh0amitz/SharpADWS): `SharpADWS.exe`
- [pkb1s/SharpAllowedToAct](https://github.com/pkb1s/SharpAllowedToAct): `SharpAllowedToAct.exe`
- [Flangvik/SharpAppLocker](https://github.com/Flangvik/SharpAppLocker): `SharpAppLocker.exe`
- [CCob/SharpBlock](https://github.com/CCob/SharpBlock): `SharpBlock.exe`
- [FatRodzianko/SharpBypassUAC](https://github.com/FatRodzianko/SharpBypassUAC): `SharpBypassUAC.exe`
- [shantanu561993/SharpChisel](https://github.com/shantanu561993/SharpChisel): `SharpChisel.exe`
- [GhostPack/SharpDPAPI](https://github.com/GhostPack/SharpDPAPI): `SharpChrome.exe`
- [djhohnstein/SharpChromium](https://github.com/djhohnstein/SharpChromium): `SharpChromium.exe`
- [chrismaddalena/SharpCloud](https://github.com/chrismaddalena/SharpCloud): `SharpCloud.exe`
- [rvrsh3ll/SharpCOM](https://github.com/rvrsh3ll/SharpCOM): `SharpCOM.exe`
- [m0rv4i/SharpCookieMonster](https://github.com/m0rv4i/SharpCookieMonster): `SharpCookieMonster.exe`
- [slyd0g/SharpCrashEventLog](https://github.com/slyd0g/SharpCrashEventLog): `SharpCrashEventLog.exe`
- [jnqpblc/SharpDir](https://github.com/jnqpblc/SharpDir): `SharpDir.exe`
- [infosecn1nja/SharpDoor](https://github.com/infosecn1nja/SharpDoor): `SharpDoor.exe`
- [GhostPack/SharpDPAPI](https://github.com/GhostPack/SharpDPAPI): `SharpDPAPI.exe`
- [GhostPack/SharpDump](https://github.com/GhostPack/SharpDump): `SharpDump.exe`
- [PwnDexter/SharpEDRChecker](https://github.com/PwnDexter/SharpEDRChecker): `SharpEDRChecker.exe`
- [mandiant/SharPersist](https://github.com/mandiant/SharPersist): `SharPersist.exe`
- [anthemtotheego/SharpExec](https://github.com/anthemtotheego/SharpExec): `SharpExec.exe`
- [fullmetalcache/SharpFiles](https://github.com/fullmetalcache/SharpFiles): `sharpfiles.exe`
- [s0lst1c3/SharpFinder](https://github.com/s0lst1c3/SharpFinder): `SharpFinder.exe`
- [FSecureLABS/SharpGPOAbuse](https://github.com/FSecureLABS/SharpGPOAbuse): `SharpGPOAbuse.exe`
- [jfmaes/SharpHandler](https://github.com/jfmaes/SharpHandler): `SharpHandler.exe`
- [ustayready/SharpHose](https://github.com/ustayready/SharpHose): `SharpHose.exe`
- [SpecterOps/SharpHound](https://github.com/SpecterOps/SharpHound): `SharpHound.exe`
- [b4rtik/SharpKatz](https://github.com/b4rtik/SharpKatz): `SharpKatz.exe`
- [swisskyrepo/SharpLAPS](https://github.com/swisskyrepo/SharpLAPS): `SharpLAPS.exe`
- [cube0x0/SharpMapExec](https://github.com/cube0x0/SharpMapExec): `SharpMapExec.exe`
- [b4rtik/SharpMiniDump](https://github.com/b4rtik/SharpMiniDump): `SharpMiniDump.exe`
- [0xthirteen/SharpMove](https://github.com/0xthirteen/SharpMove): `SharpMove.exe`
- [S3cur3Th1sSh1t/SharpNamedPipePTH](https://github.com/S3cur3Th1sSh1t/SharpNamedPipePTH): `SharpNamedPipePTH.exe`
- [juliourena/SharpNoPSExec](https://github.com/juliourena/SharpNoPSExec): `SharpNoPSExec.exe`
- [rvrsh3ll/SharpPrinter](https://github.com/rvrsh3ll/SharpPrinter): `SharpPrinter.exe`
- [0xthirteen/SharpRDP](https://github.com/0xthirteen/SharpRDP): `SharpRDP.exe`
- [jnqpblc/SharpReg](https://github.com/jnqpblc/SharpReg): `SharpReg.exe`
- [Mayyhem/SharpSCCM](https://github.com/Mayyhem/SharpSCCM): `SharpSCCM.exe`
- [breakfix/SharpSCOM](https://github.com/breakfix/SharpSCOM): `SharpSCOM.exe`
- [djhohnstein/SharpSearch](https://github.com/djhohnstein/SharpSearch): `SharpSearch.exe`
- [G0ldenGunSec/SharpSecDump](https://github.com/G0ldenGunSec/SharpSecDump): `SharpSecDump.exe`
- [fullmetalcache/SharpFiles](https://github.com/fullmetalcache/SharpFiles): `sharpshares.exe`
- [mitchmoser/SharpShares](https://github.com/mitchmoser/SharpShares): `SharpShares.exe`
- [HunnicCyber/SharpSniper](https://github.com/HunnicCyber/SharpSniper): `SharpSniper.exe`
- [JamesCooteUK/SharpSphere](https://github.com/JamesCooteUK/SharpSphere): `SharpSphere.exe`
- [jnqpblc/SharpSpray](https://github.com/jnqpblc/SharpSpray): `SharpSpray.exe`
- [lefayjey/SharpSQLPwn](https://github.com/lefayjey/SharpSQLPwn): `SharpSQLPwn.exe`
- [0xthirteen/SharpStay](https://github.com/0xthirteen/SharpStay): `SharpStay.exe`
- [logangoins/SharpSuccessor](https://github.com/logangoins/SharpSuccessor): `SharpSuccessor.exe`
- [jnqpblc/SharpSvc](https://github.com/jnqpblc/SharpSvc): `SharpSvc.exe`
- [jnqpblc/SharpTask](https://github.com/jnqpblc/SharpTask): `SharpTask.exe`
- [HuskyHacks/SharpTokenFinder](https://github.com/HuskyHacks/SharpTokenFinder): `SharpTokenFinder.exe`
- [GhostPack/SharpUp](https://github.com/GhostPack/SharpUp): `SharpUp.exe`
- [tevora-threat/SharpView](https://github.com/tevora-threat/SharpView): `SharpView.exe`
- [mgeeky/SharpWebServer](https://github.com/mgeeky/SharpWebServer): `SharpWebServer.exe`
- [r3nhat/SharpWifiGrabber](https://github.com/r3nhat/SharpWifiGrabber): `SharpWifiGrabber.exe`
- [GhostPack/SharpWMI](https://github.com/GhostPack/SharpWMI): `SharpWMI.exe`
- [nettitude/SharpWSUS](https://github.com/nettitude/SharpWSUS): `SharpWSUS.exe`
- [nccgroup/nccfsas](https://github.com/nccgroup/nccfsas): `SharpZeroLogon.exe`
- [matterpreter/Shhmon](https://github.com/matterpreter/Shhmon): `Shhmon.exe`
- [SnaffCon/Snaffler](https://github.com/SnaffCon/Snaffler): `Snaffler.exe`
- [RedSiege/SqlClient](https://github.com/RedSiege/SqlClient): `SqlClient.exe`
- [FuzzySecurity/StandIn](https://github.com/FuzzySecurity/StandIn): `StandIn.exe`
- [V1V1/SharpScribbles](https://github.com/V1V1/SharpScribbles): `StickyNotesExtract.exe`
- [CCob/SweetPotato](https://github.com/CCob/SweetPotato): `SweetPotato.exe`
- [V1V1/SharpScribbles](https://github.com/V1V1/SharpScribbles): `ThunderFox.exe`
- [MartinIngesen/TokenStomp](https://github.com/MartinIngesen/TokenStomp): `TokenStomp.exe`
- [dsnezhkov/TruffleSnout](https://github.com/dsnezhkov/TruffleSnout): `TruffleSnout.exe`
- [rasta-mouse/Watson](https://github.com/rasta-mouse/Watson): `Watson.exe`
- [eladshamir/Whisker](https://github.com/eladshamir/Whisker): `Whisker.exe`
- [peass-ng/PEASS-ng](https://github.com/peass-ng/PEASS-ng): `winPEAS.exe`
- [airzero24/WMIReg](https://github.com/airzero24/WMIReg): `WMIReg.exe`
<!-- catalog:end -->
