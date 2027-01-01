# SharpCollection

This is the GitHub Actions version of [Flangvik's SharpCollection](https://github.com/Flangvik/SharpCollection). It follows the original collection's Windows folder layout and builds the C# utilities from pinned upstream commits.

# OpSec

Inspect the upstream source before using a binary. An attestation identifies the workflow that produced a file; it doesn't tell you whether the program is safe to run.

<details>
<summary>Verify a binary's build provenance</summary>

```sh
gh attestation verify NetFramework_4.7_Any/Rubeus.exe -R Adamkadaban/SharpCollection --source-ref refs/heads/main
```

</details>

# GitHub Actions

At 03:00 UTC each day, the [build workflow](https://github.com/Adamkadaban/SharpCollection/actions/workflows/build.yaml) checks the tracked upstream branches. It builds changed tools on Windows and verifies artifact digests and attestations before publication. A failed upstream build keeps its previous binaries and pinned commit so it can be retried.

Pushes to `main` select tools whose build settings changed since the last successful push run. A build-script change alone doesn't select any tools. Manual runs can request a full rebuild or check for upstream changes.

<!-- catalog:start -->
This workflow enables **101 of 104** entries in `config.yaml`.
<!-- catalog:end -->

# Available builds

> :heavy_check_mark: built | :x: not built | :warning: inactive pipeline
>
> This is [Flangvik's build matrix](https://github.com/Flangvik/SharpCollection/blob/3d217aaffdcff23be190907f1016ca6305ce528e/README.md#available-builds). For this GitHub Actions version's targets, see `config.yaml`.

| Tools \ .NET Framework | NET 4.0 |  NET 4.5 |  NET 4.7 |
| --------------- | --------------- | --------------- | --------------- |
| ADCollector `¹` | :x: | :x: |  :heavy_check_mark:|
| ADCSPwn | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| ADFSDump | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| ADSearch | :x: | :x: |  :heavy_check_mark: |
| AtYourService `²` | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| BadAssMacros | :x: | :heavy_check_mark: |  :heavy_check_mark: |
| BetterSafetyKatz | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| Certify `³` | :x: | :x: |  :heavy_check_mark: |
| CheeseTools `⁴` | :x: | :x: |  :heavy_check_mark: |
| DeployPrinterNightmare | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| EDD | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| Evasor `²` | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| Farmer | :x: | :x: |  :heavy_check_mark: |
| ForgeCert | :x: | :heavy_check_mark: |  :heavy_check_mark: |
| GMSAPasswordReader | :x: | :x: |  :heavy_check_mark: |
| Group3r | :x: | :heavy_check_mark: |  :heavy_check_mark:|
| Grouper2 | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| Internal-Monologue | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| InveighZero | :warning: | :warning: |  :warning:|
| KrbRelay `³` | :x: | :x: |  :heavy_check_mark:|
| KrbRelayUp `³` | :x: | :x: |  :heavy_check_mark:|
| LockLess | :heavy_check_mark: | :heavy_check_mark: | :heavy_check_mark: |
| Moriarty | :x: | :heavy_check_mark: | :heavy_check_mark: |
| PassTheCert | :heavy_check_mark: | :heavy_check_mark: | :heavy_check_mark: |
| PurpleSharp | :x: | :heavy_check_mark: | :heavy_check_mark: |
| Rubeus | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| RunasCs | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SafetyKatz | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SauronEye | :x: | :x: |  :heavy_check_mark:|
| Scout `⁷` | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SearchOutlook | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpSCOM `³` | :x: | :x: |  :heavy_check_mark: |
| Seatbelt | :heavy_check_mark: | :x: | :heavy_check_mark: |
| ShadowSpray `³` | :x: | :x: |  :heavy_check_mark:|
| Sharp-SMBExec | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpADWS | :x: | :x: |  :heavy_check_mark: |
| SharpAllowedToAct | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpAppLocker | :x: | :heavy_check_mark: | :heavy_check_mark: |
| SharpBlock `⁵` | :heavy_check_mark: | :heavy_check_mark: |  :x: |
| SharpBypassUAC | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpChisel | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpChrome | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpChromium | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpCloud | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpCOM | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpCookieMonster | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpCrashEventLog | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpDir | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpDoor `⁶` | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpDPAPI | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpDump | :heavy_check_mark: | :heavy_check_mark: | :heavy_check_mark: |
| SharpEDRChecker | :heavy_check_mark: | :heavy_check_mark: | :heavy_check_mark: |
| SharpExec | :heavy_check_mark: | :heavy_check_mark: | :heavy_check_mark: |
| SharPersist | :heavy_check_mark: | :heavy_check_mark: | :heavy_check_mark: |
| SharpFiles | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpFinder | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpGPOAbuse | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpHandler | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpHose | :x: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpHound | :x: | :x: |  :heavy_check_mark: |
| SharpKatz | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpKiller | :x: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpLaps | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpMapExec | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpMiniDump | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpMove | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpNamedPipePTH | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpNoPSExec | :x: | :x: |  :heavy_check_mark:|
| SharpPrinter | :x: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpRDP | :x: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpReg | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpSCCM | :x: | :x: |  :heavy_check_mark:|
| SharpSearch | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpSecDump | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpShares | :heavy_check_mark: | :heavy_check_mark: | :heavy_check_mark: |
| SharpSMBSpray | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpSphere | :x: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpSpray | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpStay | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpSuccessor | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpSvc | :x: | :x: |  :heavy_check_mark: |
| SharpSystemTriggers `⁸` | :warning: | :warning: |  :warning:|
| SharpSniper | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpSQLPwn | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpTask | :heavy_check_mark: | :heavy_check_mark: | :heavy_check_mark: |
| SharpTokenFinder | :x: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpUp | :heavy_check_mark: | :heavy_check_mark: | :heavy_check_mark: |
| SharpView | :x: | :heavy_check_mark: |  :heavy_check_mark:|
| SharpWMI | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpWebServer | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpWifiGrabber | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpWSUS | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| SharpZeroLogon | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| Shhmon | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| Snaffler | :x: |:heavy_check_mark:|:x:|
| SpoolSample | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SqlClient | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| StandIn | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| StickyNotesExtract | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| SweetPotato | :x: | :heavy_check_mark: |  :heavy_check_mark:|
| ThreatCheck | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| ThunderFox |:heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark: |
| TruffleSnout | :x: | :heavy_check_mark: |  :heavy_check_mark:|
| TokenStomp | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| Watson | :heavy_check_mark: | :heavy_check_mark: | :heavy_check_mark: |
| winPEAS | :x: | :heavy_check_mark: |  :heavy_check_mark: |
| WMIReg | :heavy_check_mark: | :heavy_check_mark: |  :heavy_check_mark:|
| Whisker | :x: | :x: |  :heavy_check_mark:|

### Footnotes

1. **ADCollector:** The 4.7 column represents a 4.6.1 target.
2. **AtYourService, Evasor:** x86 and x64 only.
3. **Certify, KrbRelay, KrbRelayUp, ShadowSpray:** The specific target is 4.7.2.
4. **CheeseTools:** The reference pipeline has no successful build on record.
5. **SharpBlock:** x86 and x64 on 4.0 and 4.5 only.
6. **SharpDoor:** x64 only.
7. **Scout:** The listed binaries predate the removal of the source repository.
8. **SharpSystemTriggers:** The reference pipeline is paused.

> :warning: **InveighZero:** All build steps are disabled in the reference pipeline.

# Sources / Credits

Project links and credits from [Flangvik's original list, including tool descriptions](https://github.com/Flangvik/SharpCollection/blob/3d217aaffdcff23be190907f1016ca6305ce528e/README.md#sources--credits):

* [ADCollector](https://github.com/dev-2null/ADCollector) - @dev-2null
* [ADCSPwn](https://github.com/bats3c/ADCSPwn) - @bats3c
* [ADSearch](https://github.com/tomcarver16/ADSearch) - @tomcarver16
* [ADFSDump](https://github.com/fireeye/ADFSDump) - @FireEye
* [AtYourService](https://github.com/mitchmoser/AtYourService) - @mitchmoser
* [BadAssMacros](https://github.com/Flangvik/BadAssMacros) - @Flangvik
* [BetterSafetyKatz](https://github.com/Flangvik/BetterSafetyKatz) - @Flangvik
* [Certify](https://github.com/GhostPack/Certify) - @harmj0y, @tifkin_
* [CheeseTools](https://github.com/klezVirus/CheeseTools) - @klezVirus
* [EDD](https://github.com/FortyNorthSecurity/EDD) - @FortyNorthSecurity
* [Evasor](https://github.com/cyberark/Evasor) - @CyberArk
* [Farmer](https://github.com/mdsecactivebreach/Farmer) - @domchell
* [ForgeCert](https://github.com/GhostPack/ForgeCert) - @tifkin_
* [GMSAPasswordReader](https://github.com/rvazarkar/GMSAPasswordReader) - @rvazarkar
* [DeployPrinterNightmare](https://github.com/Flangvik/DeployPrinterNightmare) - @Flangvik
* [Grouper2](https://github.com/l0ss/Grouper2) - @mikeloss
* [Group3r](https://github.com/Group3r/Group3r) - @mikeloss
* [Internal-Monologue](https://github.com/eladshamir/Internal-Monologue) - @elad_shamir
* [KrbRelay](https://github.com/cube0x0/KrbRelay) - @cube0x0
* [KrbRelayUp](https://github.com/Dec0ne/KrbRelayUp) - @dec0ne
* [LockLess](https://github.com/GhostPack/LockLess) - @GhostPack
* [Moriarty](https://github.com/BC-SECURITY/Moriarty)
* [PassTheCert](https://github.com/AlmondOffSec/PassTheCert) - @AlmondOffSec
* [PurpleSharp](https://github.com/mvelazc0/PurpleSharp) - @mvelazc0
* [Rubeus](https://github.com/GhostPack/Rubeus) - @GhostPack
* [RunasCs](https://github.com/antonioCoco/RunasCs) - @splinter_code
* [SafetyKatz](https://github.com/GhostPack/SafetyKatz) - @gentilkiwi, @subTee, @GhostPack
* [SauronEye](https://github.com/vivami/SauronEye) - @_vivami
* [Scout](https://github.com/jaredhaight/scout) - @jaredhaight
* [SearchOutlook](https://github.com/RedLectroid/SearchOutlook) - @RedLectroid
* [Seatbelt](https://github.com/GhostPack/Seatbelt) - @GhostPack
* [ShadowSpray](https://github.com/Dec0ne/ShadowSpray)
* [Sharp-SMBExec](https://github.com/checkymander/Sharp-SMBExec) - @checkymander
* [SharpADWS](https://github.com/wh0amitz/SharpADWS) - @wh0amitz
* [SharpAllowedToAct](https://github.com/pkb1s/SharpAllowedToAct) - @pkb1s
* [SharpAppLocker](https://github.com/Flangvik/SharpAppLocker) - @Flangvik
* [SharpBlock](https://github.com/CCob/SharpBlock) - @CCob
* [SharpBypassUAC](https://github.com/FatRodzianko/SharpBypassUAC) - @rodzianko
* [SharpChisel](https://github.com/shantanu561993/SharpChisel) - @shantanu561993
* [SharpChrome](https://github.com/GhostPack/SharpDPAPI) - @GhostPack
* [SharpChromium](https://github.com/djhohnstein/SharpChromium) - @djhohnstein
* [SharpCloud](https://github.com/chrismaddalena/SharpCloud) - @chrismaddalena
* [SharpCOM](https://github.com/rvrsh3ll/SharpCOM) - @424f424f
* [SharpCookieMonster](https://github.com/m0rv4i/SharpCookieMonster) - @m0rv4i
* [SharpCrashEventLog](https://github.com/slyd0g/SharpCrashEventLog) - @slyd0g, @limbenjamin
* [SharpDir](https://github.com/jnqpblc/SharpDir) - @jnqpblc
* [SharpDoor](https://github.com/infosecn1nja/SharpDoor) - @infosecn1nja
* [SharpDPAPI](https://github.com/GhostPack/SharpDPAPI) - @GhostPack
* [SharpDump](https://github.com/GhostPack/SharpDump) - @GhostPack
* [SharpEDRChecker](https://github.com/PwnDexter/SharpEDRChecker) - @PwnDexter
* [SharPersist](https://github.com/fireeye/SharPersist)
* [SharpExec](https://github.com/anthemtotheego/SharpExec) - @anthemtotheego
* [SharpFiles](https://github.com/fullmetalcache/SharpFiles) - @fullmetalcache
* [SharpFinder](https://github.com/s0lst1c3/SharpFinder)
* [SharpGPOAbuse](https://github.com/FSecureLABS/SharpGPOAbuse) - @FSecureLABS
* [SharpHandler](https://github.com/jfmaes/SharpHandler) - @Jean_Maes_1994
* [SharpHose](https://github.com/ustayready/SharpHose) - @ustayready
* [SharpHound](https://github.com/BloodHoundAD/SharpHound) - @BloodHoundAD
* [SharpKatz](https://github.com/b4rtik/SharpKatz) - @b4rtik
* [SharpKiller](https://github.com/S1lkys/SharpKiller) - @ZeroMemoryEx, @S1lky_1337
* [SharpLaps](https://github.com/swisskyrepo/SharpLAPS) - @pentest_swissky
* [SharpMapExec](https://github.com/cube0x0/SharpMapExec) - @byt3bl33d3r, @cube0x0
* [SharpMiniDump](https://github.com/b4rtik/SharpMiniDump) - @b4rtik
* [SharpNamedPipePTH](https://github.com/S3cur3Th1sSh1t/SharpNamedPipePTH) - @S3cur3Th1sSh1t
* [SharpNoPSExec](https://github.com/juliourena/SharpNoPSExec) - @juliourena
* [SharpMove](https://github.com/0xthirteen/SharpMove) - @0xthirteen
* [SharpPrinter](https://github.com/rvrsh3ll/SharpPrinter) - @424f424f
* [SharpRDP](https://github.com/0xthirteen/SharpRDP) - @0xthirteen
* [SharpReg](https://github.com/jnqpblc/SharpReg) - @jnqpblc
* [SharpSecDump](https://github.com/G0ldenGunSec/SharpSecDump) - @G0ldenGunSec
* [SharpSCCM](https://github.com/Mayyhem/SharpSCCM) - @_Mayyhem
* [SharpSCOM](https://github.com/breakfix/SharpSCOM) - @breakfix
* [SharpSearch](https://github.com/djhohnstein/SharpSearch) - @djhohnstein
* [SharpSMBSpray](https://github.com/rvrsh3ll/SharpSMBSpray) - @424f424f
* [SharpShares](https://github.com/djhohnstein/SharpShares) - @djhohnstein
* [SharpSphere](https://github.com/JamesCooteUK/SharpSphere) - @jkcoote, @grzryc
* [SharpSpray](https://github.com/jnqpblc/SharpSpray) - @jnqpblc
* [SharpStay](https://github.com/0xthirteen/SharpStay) - @0xthirteen
* [SharpSuccessor](https://github.com/yourusername/SharpSuccessor)
* [SharpSvc](https://github.com/jnqpblc/SharpSvc) - @jnqpblc
* [SharpSystemTriggers](https://github.com/cube0x0/SharpSystemTriggers) - @cube0x0
* [SharpSniper](https://github.com/HunnicCyber/SharpSniper) - @hunniccyber
* [SharpSQLPwn](https://github.com/lefayjey/SharpSQLPwn) - @lefayjey
* [SharpTask](https://github.com/jnqpblc/SharpTask) - @jnqpblc
* [SharpTokenFinder](https://github.com/HuskyHacks/SharpTokenFinder)
* [SharpUp](https://github.com/GhostPack/SharpUp) - @GhostPack
* [SharpView](https://github.com/tevora-threat/SharpView) - @tevora-threat
* [SharpWMI](https://github.com/GhostPack/SharpWMI) - @GhostPack
* [SharpWebServer](https://github.com/mgeeky/SharpWebServer) - @mariuszbit
* [SharpWifiGrabber](https://github.com/r3nhat/SharpWifiGrabber) - @r3n_hat
* [SharpWSUS](https://github.com/nettitude/SharpWSUS) - @naborstudio
* [SharpZeroLogon](https://github.com/nccgroup/nccfsas/tree/main/Tools/SharpZeroLogon) - @buffaloverflow
* [Shhmon](https://github.com/matterpreter/Shhmon) - @Shhmon
* [SpoolSample](https://github.com/leechristensen/SpoolSample) - @tifkin_
* [Snaffler](https://github.com/SnaffCon/Snaffler) - @l0ss, @Sh3r4
* [SqlClient](https://github.com/FortyNorthSecurity/SqlClient) - @FortyNorthSecurity
* [StandIn](https://github.com/FuzzySecurity/StandIn) - @FuzzySec
* [StickyNotesExtract](https://github.com/V1V1/SharpScribbles) - @V1V1
* [SweetPotato](https://github.com/CCob/SweetPotato) - @CCob
* [ThreatCheck](https://github.com/rasta-mouse/ThreatCheck) - @rasta-mouse
* [ThunderFox](https://github.com/V1V1/SharpScribbles) - @V1V1
* [TruffleSnout](https://github.com/dsnezhkov/TruffleSnout) - @dsnezhkov
* [TokenStomp](https://github.com/MartinIngesen/TokenStomp) - @GabrielLandau, @Mrtn9
* [Watson](https://github.com/rasta-mouse/Watson) - @rasta-mouse
* [winPEAS](https://github.com/carlospolop/privilege-escalation-awesome-scripts-suite) - @carlospolop
* [WMIReg](https://github.com/airzero24/WMIReg) - @airzero24
* [Whisker](https://github.com/eladshamir/Whisker) - @elad_shamir
