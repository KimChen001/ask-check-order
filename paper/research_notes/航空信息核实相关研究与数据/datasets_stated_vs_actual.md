# Public datasets pairing a stated / announced / predicted number with the realized outcome (aviation, ground transport, maritime) — access terms

Research date: 2026-12-05. Method: official pages read with a web-fetch tool (quotes below are the wording returned for that page); where a page could not be read, this is stated. Verification tags used in the table and notes:
- [P] = read on the official page in this session;
- [S] = seen only in a search-result snippet (page not opened);
- [3rd] = third-party source, not the data owner;
- [X] = page could not be read (error noted).
No accounts were created and no forms were submitted.

## Q0. Summary table — one row per dataset

### Takeaway
Only a few sources are free, open and redistributable while holding both a stated and a realized value: BTS On-Time (scheduled vs actual), IEM/NOAA TAF vs METAR (forecast vs observed), the public ASPM modules (aggregate only), and Danish AIS (crew-entered destination/ETA vs observed track). The richest "stated vs realized" aviation sources (ASPM Individual Flights, SWIM TFMS ETAs/EDCTs, EUROCONTROL filed-vs-flown, OpenSky, DrivenData/NASA Fuser extracts) are either login-gated with no academic category (ASPM), free but bound by no-redistribution terms (EUROCONTROL, OpenSky, DrivenData), or real-time feeds with no public archive (SWIM, ATCSCC advisories past 15 days).

### Cited Findings

| # | Dataset (owner) | "Stated" field | "Realized" field | Coverage / resolution | Login / application / cost | Research use & redistribution terms | Papers that used it (verification) | URL |
|---|---|---|---|---|---|---|---|---|
| 1 | FAA ASPM — public modules: Airport Analysis, City Pair, Taxi Times (FAA) | Scheduled and flight-plan times (aggregate) [P] | Actual departure/arrival times and delays (aggregate) [P] | 77 airports: 55 from Jan 2000, +20 from Oct 2004, +2 from Jan 2007; download "by hour and by quarter" [P] | No login for public modules, available ~60 days after month end [P] | No license text found for public outputs; system Rules of Behavior govern logged-in use [P] | ERAU dissertation predicting AAR from ASPM (search-level) [S] | https://aspmhelp.faa.gov/index/Aviation_Performance_Metrics_(APM).html |
| 2 | FAA ASPM — Airport module 15-min data with called AAR/ADR, runway config, weather; Individual Flights; preliminary data (FAA) | Called/facility arrival & departure rates (AAR/ADR) — field names not confirmed on the page read; scheduled + flight-plan times per flight [P] | Actual arrivals/departures; actual times per flight [P] | Same 77 airports; 15-min/quarter-hour and hourly [P]/[S] | Login required; access form "User Category" lists only FAA Employee, FAA Contractor, Other Government Agency, Airline, Airport — no academic option [P] | System is for "official U.S. Government information" [P]; no redistribution clause for data found | Same as above | https://www.aspm.faa.gov/sysMailTo.asp ; https://www.aspm.faa.gov/Policy.html |
| 3 | BTS Reporting Carrier On-Time Performance (US DOT BTS) | CRSDepTime, CRSArrTime, CRSElapsedTime (scheduled) [P] | DepTime, ArrTime, ActualElapsedTime, delays; Tail_Number; Carrier/Weather/NAS/Security/LateAircraftDelay minutes [P] | US domestic, reporting carriers; 1987–present (latest Sep 2026); delay causes from 6/2003; per flight [P] | Public, no login, free [P] | Dataset page shows no license text [P]; DOT library FAQ: "no copyright restrictions or charges for use of DOT publications" [P] | Wang et al. 2017, arXiv:1701.05556 (BTS departure records) [P]; Kafle & Zou 2016 TR-B 93:520–542 exists, data source not confirmed [S] | https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr |
| 4 | FAA SWIM / SCDS (TFMS flight data: flight plans, ETA updates, TMIs incl. GDP/AFP, EDCTs) (FAA) | Filed flight plan, ETAs, EDCTs, TMI advisories (content not re-verified this session) | Departure/arrival messages, track (not re-verified) | NAS-wide, real-time streaming; no archive found | "you must request an account from us" [P]; fee and academic eligibility NOT confirmed (support pages returned 403) [X] | Redistribution allowed only if "you may not characterize it as FAA data" [P]; not for NAS-impacting use [P]; LADD blocking applies to historical data too [P] | None verified this session | https://support.swim.faa.gov/hc/en-us/article_attachments/29623502764692 |
| 5 | NASA Sherlock Data Warehouse / Open Data Portal (NASA Ames) | Not stated on the page for the open portal | ATAC data (open portal) [P] | "2-years' worth of recent ATAC data" (open portal) [P] | Account via NASA guest authentication [P] | Terms not stated on page [P] | None verified | https://www.nasa.gov/ames/aviationsystems/sherlock-data-warehouse/ |
| 6 | NASA Digital Information Platform (DIP) — public Fuser feeds (NASA) | Fuser flight summary (likely includes estimates; not verified) | Fuser actuals (not verified) | Public tier limited to N90 (New York) and I90 (Houston) TRACONs [S] | Public account with justification questionnaire; "without the need for legal agreements" [S] | Not read [S] | None verified | https://www.nasa.gov/directorates/armd/aosp/atm-x/dip/dip-services |
| 7 | FAA ATCSCC Advisories Database (FAA) | GDP/GS/AFP advisories with planned END time | Cancellation advisories (actual end) | US NAS; only advisories "sent within the past 15 days" [P] | No login mentioned [P] | No terms text on page [P] | NASA NTRS GDP-duration papers (planned vs actual duration) [S]; U. Alberta work using the TMI Advisories database [S] | https://www.fly.faa.gov/adv/advADB |
| 8 | ASPM Advisories module (NTML Data Warehouse) (FAA) | GDP/GS, AFP, CTOP, reroute advisories [P] | Not confirmed (planned vs actual not described) [P] | Date range not stated [P] | Login status not stated on help page [P] | Not stated | None verified | https://aspmhelp.faa.gov/index/ASPM_Advisories.html |
| 9 | OpenSky Network historical DB (Trino: flights_data4, state_vectors_data4) (OpenSky Network, Switzerland) | None (no schedule/plan field; callsign only) | firstseen/lastseen, estimated dep/arr airport; ADS-B state vectors [P] | Global, crowdsourced coverage; state vectors from 2013, flights from 2016 [P] | Register + "Request Data Access" application, reviewed; free for eligible groups [P] | Non-profit research/education only; "You will not distribute, disclose, transfer or otherwise make available the data set(s)" [P, licence copy on Zenodo]; must cite and send OpenSky a copy of publications [P] | Strohmeier et al. 2021, ESSD 13:357 (dataset paper) [S]; Schäfer et al. 2014 "Bringing up OpenSky" (required citation) [P] | https://openskynetwork.github.io/opensky-api/trino.html |
| 10 | EUROCONTROL Aviation Data Repository for Research (ADRR) (EUROCONTROL) | Flight profile "as filed in the flight plan" [P] | Flight profile "as actually flown" (radar-updated) [P] | European commercial flights; ToU says four non-consecutive months/year; page says expanding to 12 months, release delay 24 → 12 months [P] | OneSky Online registration with academic/professional email, request vetted, ToU signed per user; downloads free [P] | R&D only; "I shall not share or distribute the Aviation Data Repository for Research" [P]; no public posting; required copyright legend on outputs [P] | arXiv:1603.02859 (deviations from planned trajectories, EUROCONTROL data via SESAR ELSA — not ADRR) [S] | https://www.eurocontrol.int/dashboard/rnd-data-archive |
| 11 | IEM TAF archive (Iowa State University) | TAF forecast: wind, gust, visibility, sky cover/levels, by forecast valid time (fx_valid) [P] | (pair with METAR below) | From 1 Jan 1996; station-level; each TAF issuance [P] | No login mentioned; free download (CSV/Excel) [P] | Disclaimer: "in the public domain"; "may be used freely by anyone for any lawful purpose" [P] | Smith & Sherry, TAF → AAR SVM (search-level) [S]; Cunningham et al. (Mosaic ATM, AMS 2012) TAF and LAMP for AAR [S] | https://mesonet.agron.iastate.edu/request/taf.php |
| 12 | IEM METAR/ASOS archive (Iowa State University; sources incl. NCEI ISD) | — | Observed METAR (ceiling, visibility, wind, raw string) [P] | Worldwide, 1900–present [P] | No login (IEM On-Demand) [P] | Same IEM disclaimer [P] | Same as above | https://mesonet.agron.iastate.edu/info/datasets/metar.html |
| 13 | NOAA Integrated Surface Database (ISD) (NOAA NCEI; mirrored on AWS NODD) | — | Hourly surface observations incl. METAR source [P/S] | >35,000 stations, some from 1901 [P] | Free, no login on AWS [P] | "open to the public and can be used as desired"; attribution requested [P] | — | https://registry.opendata.aws/noaa-isd |
| 14 | MBTA performance data: Open Data Portal + LAMP (MBTA/MassDOT) | Predictions NOT confirmed in any public file [P] | Rapid transit arrivals/departures, headways, travel times [P] | Subway; Open Data Portal from 2016; LAMP daily Parquet [P] | No login mentioned [P] | "governed by the MassDOT Developers License Agreement" (text not read) [P] | — | https://www.mbta.com/developers/mbta-performance-data ; https://performancedata.mbta.com/ |
| 15 | MBTA prediction archive (prediction_loc) (MBTA) | Archived GTFS-rt predictions | — | — | Needs MBTA AWS credentials (user's prior knowledge); MBTA reply calls internal archive "largely deprecated" [S] | Not public | — | https://github.com/mbta/prediction_loc |
| 16 | NYC MTA GTFS-rt (MTA) | Live TripUpdates (predictions) | Not archived by MTA as predicted-vs-actual | MTA archive page reportedly has monthly rollups of train locations [S/3rd] | — | — | No official paired archive found | https://new.mta.info/developers |
| 17 | Danish Maritime Authority historical AIS (DMA / now Danish Emergency Management Agency) | Destination and ETA (crew-entered) columns [3rd] | Observed positions, timestamps (port arrival derivable) | Danish waters; daily CSV zips [P] | Free download, no registration mentioned [P] | Conditions page 404; snippet: "worldwide, free, non-exclusive and otherwise unlimited user right", credit DMA [S] | — | https://www.dma.dk/safety-at-sea/navigational-information/ais-data |
| 18 | ACM DEBS 2018 Grand Challenge (AIS destination & ETA prediction) | AIS reported destination | Labeled true destination and arrival time [S] | Mediterranean ports [S] | Download location not found | Not found | Bodunov et al. 2018, arXiv:1810.05567 [S]; arXiv:1810.00096 (nearest neighbour) [S] | https://arxiv.org/abs/1810.05567 |
| 19 | NASA/DrivenData "Run-way Functions" (runway configuration prediction) | LAMP weather forecasts, ETDs, TFM/TBFM estimated arrival times [P] | Actual runways/times, MFS events, actual configuration labels [P] | 10 US airports, ~1 year; 2022 [P] | Join competition on DrivenData [S] | "Participants must use the Data solely for the purpose and duration of the Competition." [P]; no redistribution [P] | None verified | https://www.drivendata.org/competitions/89/competition-nasa-airport-configuration/page/420/ |
| 20 | NASA/DrivenData "Pushback to the Future" | etd (estimated departure), tfm/tbfm estimated arrival, LAMP forecasts [P] | standtimes actual pushback; runways; config [P] | 10 US airports (KATL, KORD, KMEM named), ~2 years; contest Feb 1–Apr 17, 2023 [P] | Join competition [S] | Same rules: competition purpose and duration only, no redistribution [P] | None verified | https://www.drivendata.org/competitions/149/competition-nasa-airport-pushback/page/677/ |

### Inferences
- For a paper that must publish or share its data, only rows 1, 3, 11–13 and (probably) 17 are safe without separate permission. Rows 9, 10, 19, 20 allow research use but forbid redistribution, so a paper could publish code and derived statistics only, and readers would need their own access.
- The cleanest open "stated vs realized" pairs for the planner scenario are: BTS scheduled vs actual (and LateAircraftDelay as a realized consequence); TAF vs METAR (forecast weather that drives capacity); ASPM public aggregate scheduled/flight-plan vs actual. The called AAR/ADR vs realized throughput pair exists in ASPM but sits behind a login that has no academic category.

### Gaps
- No public, long-horizon archive was found for FAA GDP/ground-stop advisories (planned end vs actual cancellation), for TFMS ETA updates, or for transit predictions vs actuals (MBTA, NYC MTA).

## Q1. FAA ASPM — what is public, how does a non-FAA researcher get access, and on what terms?

### Takeaway
Without a login the public can see Airport Analysis, City Pair Analysis and Taxi Time data. Individual flights and preliminary data need a login, and the official access form offers elevated access only to FAA staff, FAA contractors, other government agencies, airlines and airports. No academic or university category appears, so a university researcher has no listed route except through one of those groups.

### Cited Findings
- The aspm.faa.gov home page could not be read ("Too many redirects") [X] — https://aspm.faa.gov/
- Public access: "General public customers without a login can access" Airport Analysis, City Pair Analysis and Taxi Time data, within 60 days after month end — [ASPM help: APM](https://aspmhelp.faa.gov/index/Aviation_Performance_Metrics_(APM).html)
- "A username and password is required to access ASPM reports that contain preliminary data." Individual flight information also requires a login — [ASPM help: APM](https://aspmhelp.faa.gov/index/Aviation_Performance_Metrics_(APM).html)
- Individual Flights module "provides information on aircraft departure and arrival times and flight delays for individual flights", compared to schedule and flight-plan times; ASPM reports also include "airport weather, runway configuration, and airport arrival and departure rates" — [ASPM help: APM](https://aspmhelp.faa.gov/index/Aviation_Performance_Metrics_(APM).html)
- Coverage: "Data are available from January 2000 to present for 55 airports." Plus 20 airports from October 2004 and 2 from January 2007 (77 total). Data Download offers airport data "by hour and by quarter" — [ASPM help: APM](https://aspmhelp.faa.gov/index/Aviation_Performance_Metrics_(APM).html)
- The help page did not show the field names "called AAR/ADR" or "15-minute" — [ASPM help: APM](https://aspmhelp.faa.gov/index/Aviation_Performance_Metrics_(APM).html). An ERAU dissertation (search snippet) says ASPM archives performance and limited weather "at 15-minute and hourly intervals" and used it to predict AAR — [ERAU dissertation](https://commons.erau.edu/edt/419) [S]
- Access request form: "Public access is already provided." and "Elevated privileges are only given to those groups listed in the 'User Category' dropdown." Categories listed: FAA Employee, FAA Contractor, Other Government Agency, Airline, Airport. Systems requestable: ASPM, OPSNET, TFMSC, ASQP — [ASPM access request form](https://www.aspm.faa.gov/sysMailTo.asp)
- Rules of Behavior: system is "provided for the processing of official U.S. Government information"; users must "protect sensitive unclassified information from unauthorized access, disclosure, modification"; must notify the administrator when access is no longer needed (e.g. project completion) — [ASPM Rules of Behavior](https://www.aspm.faa.gov/Policy.html)
- A search summary suggested some FAA systems use MyAccess for external users, but no page read in this session confirmed that ASPM itself uses MyAccess; the ASPM form above is the route the ASPM pages point to — [MyAccess registration help](https://myaccessreg.faa.gov/registrationhelp) [S]

### Inferences
- The user's prior note that individual flights "need a login requested through MyAccess" is consistent on the login requirement; the MyAccess channel itself was not confirmed for ASPM in this pass.
- A university researcher would likely need FAA sponsorship (e.g., working under an FAA contract or a government partner) to get Individual Flights or the 15-minute called-rate data. Even then, the Rules of Behavior treat it as government information, so redistribution in a paper's replication package is unlikely to be allowed.

### Gaps
- Exact 15-minute field names (e.g., facility-set "called" AAR/ADR vs actual counts) were not confirmed on an official page this session.
- No explicit license or redistribution statement was found for the public (no-login) ASPM outputs.
- Whether a university can be sponsored under "Other Government Agency" or "FAA Contractor" is not stated.

## Q2. BTS Reporting Carrier On-Time Performance — fields and terms

### Takeaway
Public, free and per-flight: scheduled (CRS) vs actual times, tail number and five delay-cause minutes including LateAircraftDelay, 1987–present. No dataset-specific license appears on the download page; the DOT library says DOT publications carry no copyright restrictions or charges and asks for citation.

### Cited Findings
- Fields: CRSDepTime/DepTime, CRSArrTime/ArrTime, CRSElapsedTime/ActualElapsedTime, DepDelay/ArrDelay (and 15-min flags), Tail_Number, CarrierDelay, WeatherDelay, NASDelay, SecurityDelay, LateAircraftDelay; years 1987–2026, latest data September 2026; Cause of Delay from 6/2003; diverted-airport info from 10/2008 — [BTS TranStats download page](https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr)
- The download page itself carries no terms-of-use or license wording (links to "Documentation" and "Web Policies and Notices" not read) — [BTS TranStats download page](https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr)
- "There are no copyright restrictions or charges for use of DOT publications." and "Please properly cite any use of DOT publications." (refers to 17 U.S.C. 105) — [DOT library FAQ](https://transportation.libanswers.com/faq/156950)
- Paper: Wang, Cao, Zhu, Wu, Hu, Barzel, Stanley (2017), "Characterizing departure delays of flights in passenger aviation network of United States": "We collect primary data of domestic departure records from Bureau of Transportation Statistics" — [arXiv:1701.05556](https://arxiv.org/abs/1701.05556)
- Paper (exists; data source not confirmed in this pass): Kafle & Zou (2016), "Modeling flight delay propagation: A new analytical-econometric approach," TR Part B 93:520–542 — [IDEAS/RePEc](https://ideas.repec.org/a/eee/transb/v93y2016ipap520-542.html) [S]

### Inferences
- As a US federal work, the data are very likely redistributable with citation; the FAQ wording covers "publications", so the paper should cite BTS and state the download date rather than claim a formal open license.

### Gaps
- BTS "Web Policies and Notices" page and the data.bts.gov terms were not read.

## Q3. FAA SWIM (SCDS) TFMS data — can a university subscribe, is it free, redistribution limits, archives?

### Takeaway
The SCDS Service Access Agreement (v1.0) requires an account and allows redistribution only if the data are not presented as FAA data, bars NAS-impacting use, and requires LADD blocking including for historical data. Eligibility for universities and cost could not be confirmed because the SWIM support pages returned 403. No FAA archive of SWIM data was confirmed; NASA Sherlock and NASA DIP are the nearest archives/portals, each with its own account process.

### Cited Findings
- "you must request an account from us"; "Using our Services does not give you ownership of any data rights." — [SCDS Service Access Agreement v1.0 (PDF)](https://support.swim.faa.gov/hc/en-us/article_attachments/29623502764692)
- Redistribution is addressed in one sentence: anyone who redistributes information from the service "may not characterize it as FAA data" — [SCDS agreement](https://support.swim.faa.gov/hc/en-us/article_attachments/29623502764692)
- "SWIM data obtained via SCDS is not intended for NAS-Impacting usage." and must not be "the sole source for any aviation-safety related, law enforcement, or judicial activity" — [SCDS agreement](https://support.swim.faa.gov/hc/en-us/article_attachments/29623502764692)
- LADD: "no data (to include historical data) may be displayed or distributed" for listed aircraft; consumers must update block lists within five business days of each monthly LADD release — [SCDS agreement](https://support.swim.faa.gov/hc/en-us/article_attachments/29623502764692)
- Additional terms per service are in "section 4.5 of the Service Description Document" (not read) — [SCDS agreement](https://support.swim.faa.gov/hc/en-us/article_attachments/29623502764692)
- SCDS General Guideline page and SWIFT onboarding page returned HTTP 403 [X] — [SCDS guideline](https://support.swim.faa.gov/hc/en-us/articles/29624824628628-SCDS-General-Guideline-and-Standards); [SWIFT onboarding](https://www.faa.gov/air_traffic/technology/swim/overview/swift-portal-on-boarding-instructions)
- Sherlock Open Data Portal is for "academia and external users"; "External users can create an account and login to the portal"; it holds "2-years' worth of recent ATAC data"; no terms stated; contact sherlock-support@lists.nasa.gov — [NASA Sherlock](https://www.nasa.gov/ames/aviationsystems/sherlock-data-warehouse/)
- NASA DIP public access (V1.7, Feb 2024): public data "without the need for legal agreements", with a justification questionnaire and limited services; public Flight Summary for N90 (New York) and I90 (Houston) TRACONs — [NASA DIP services](https://www.nasa.gov/directorates/armd/aosp/atm-x/dip/dip-services) [S]
- MIT Lincoln Laboratory: no SWIM archive found; the only LL hit was a tool to query OpenSky — [MIT LL OpenSky query tool](https://www.ll.mit.edu/partner-us/available-technologies/generate-and-execute-queries-opensky) [S]

### Inferences
- Redistributing raw TFMS messages in a paper's data package looks permitted in principle (if not labelled FAA data and with LADD aircraft removed), but the per-service section 4.5 terms may add limits; this must be checked before release.
- A researcher would have to collect TFMS ETAs/EDCTs prospectively (live subscription) since no public historical archive was confirmed.

### Gaps
- Fee, eligibility of universities/foreign nationals, and SCDS data retention were not confirmed (403 on support pages). Commonly reported as free, but not verified here.
- Sherlock full-warehouse access terms and whether TFMS/flight-plan data are available to academics were not stated on the page.

## Q4. FAA ATCSCC advisories (GDP/ground stop planned end vs actual cancellation) and NTML — public? archive?

### Takeaway
The public ATCSCC advisories database only covers the past 15 days. Longer histories sit in the NTML Data Warehouse behind the ASPM Advisories module, whose access rules were not stated. Research papers on planned vs actual GDP duration exist (NASA), but no public bulk dataset was found.

### Cited Findings
- The ATCSCC advisory page shows the latest advisory and links to a database form covering advisories "sent within the past 15 days"; no login mentioned; no terms text — [FAA ATCSCC Advisories](https://www.fly.faa.gov/adv/advADB)
- ASPM Advisories draws on the "National Traffic Management Log Data Warehouse" and summarizes "Ground Delay Programs and Ground Stops (GDP and GS)" and "Airspace Flow Programs, Collaborative Trajectory Options, and Re-Reroutes"; earliest date and login requirement not stated — [ASPM Advisories help](https://aspmhelp.faa.gov/index/ASPM_Advisories.html)
- NASA study: actual GDP duration is on average shorter than both initial and final planned durations; planned duration often under- or over-estimates actual — [NASA NTRS 20110018181](https://ntrs.nasa.gov/api/citations/20110018181/downloads/20110018181.pdf) [S]; [NASA NTRS 20110018176](https://ntrs.nasa.gov/api/citations/20110018176/downloads/20110018176.pdf) [S]
- A University of Alberta work used the "Traffic Management Initiative (TMI) Advisories database" with TAF and flight data — [U. Alberta ERA](https://era.library.ualberta.ca/items/b15ab7b1-a313-44cb-8adc-412b6aac1ea2/download/689525f9-1ce2-4384-96d0-162e5348b14c) [S]
- Regression study of GDP excess delay (rate setting, revisions, duration) — [arXiv:2405.11211](https://arxiv.org/pdf/2405.11211) [S]

### Inferences
- A planned-end vs actual-end dataset could be built prospectively by polling the public 15-day window daily; historical reconstruction would need ASPM Advisories access or the authors of the papers above.

### Gaps
- Whether NTML is accessible to non-FAA researchers, and the data source/terms used by the NASA and Alberta studies, were not confirmed.

## Q5. OpenSky Network — research use and redistribution

### Takeaway
Free historical access (Trino) for university researchers, government and aviation authorities after an application; non-profit research only; no redistribution of the data sets; must cite and send publications to OpenSky. OpenSky provides realized times only (first/last seen), so it needs a separate "stated" source such as BTS schedules or EUROCONTROL filed plans.

### Cited Findings
- Eligible: "university-affiliated researchers, governmental organisations, and aviation authorities"; commercial users "must contact us for a licence"; access via My OpenSky → Request Data Access, reviewed; may be revoked for misuse — [OpenSky Trino docs](https://openskynetwork.github.io/opensky-api/trino.html)
- Tables: state_vectors_data4 (from 2013) and flights_data4 (from 2016) with firstseen, lastseen, estdepartureairport, estarrivalairport — [OpenSky Trino docs](https://openskynetwork.github.io/opensky-api/trino.html)
- Official terms page returned HTTP 403 [X] — https://opensky-network.org/about/terms-of-use
- Licence copy distributed with a Zenodo record: "solely for the purpose of non-profit research, non-profit education" (plus commercial internal testing and government purposes); "You will not distribute, disclose, transfer or otherwise make available the data set(s)"; must cite and provide OpenSky "a copy of (or a link to)" publications — [OpenSky licence (Zenodo copy)](https://zenodo.org/records/6325961/files/LICENSE.txt?download=1)
- Dataset paper: Strohmeier, Olive, Lübbe, Schäfer, Lenders (2021), "Crowdsourced air traffic data from the OpenSky Network 2019–2020", ESSD 13:357; flight lists published on Zenodo with a separate LICENSE.txt — [ESSD article](https://essd.copernicus.org/articles/13/357/2021/essd-13-357-2021.pdf) [S]; [Zenodo record](https://zenodo.org/record/6411336) [S]

### Inferences
- The Zenodo licence copy may not be the current version of OpenSky's terms; the live terms page could not be read.

### Gaps
- Whether the ESSD/Zenodo flight-list files are under the same no-redistribution licence (they are already public on Zenodo) was not confirmed.

## Q6. EUROCONTROL Aviation Data Repository for Research (ADRR) — access and terms

### Takeaway
ADRR gives each flight's profile as filed and as actually flown, free, for R&D after OneSky registration and vetting. Terms forbid sharing or public posting of the data and require a fixed copyright legend on outputs.

### Cited Findings
- Contents: flight information and planned and actual trajectories plus airspace/route network; access by OneSky Online registration with academic or professional email, vetted request, ToU accepted, free downloads; "open for all R&D use"; coverage expanding from 4 to 12 months per year and release lag shrinking from 24 to 12 months; page says >100 million flight records from October 2026 and expects all months 2015–2025 by January 2027 (stated as a plan) — [EUROCONTROL ADRR page](https://www.eurocontrol.int/dashboard/rnd-data-archive)
- ToU (FNI Doc24 v11, April 2025): flight profile "both as filed in the flight plan, and as actually flown"; "four non-consecutive calendar months each year" — [ADRR Terms of Use (PDF)](https://www.eurocontrol.int/sites/default/files/2025-04/eurocontol-aviation-data-repository-research-terms-of-use.pdf)
- ToU: "I shall not share or distribute the Aviation Data Repository for Research"; must not display it on "any public bulletin board, ftp site, worldwide web site"; R&D only; free of charge; commercial use = selling the data or products containing it; R&D with potentially commercial outcome is in principle not commercial if not reliant on continued use — [ADRR ToU](https://www.eurocontrol.int/sites/default/files/2025-04/eurocontol-aviation-data-repository-research-terms-of-use.pdf)
- ToU Article 6: outputs must carry a legend starting "This document/R&D product has been created with or contains elements of" ADRR; Belgian law applies — [ADRR ToU](https://www.eurocontrol.int/sites/default/files/2025-04/eurocontol-aviation-data-repository-research-terms-of-use.pdf)
- Metadata: "actual" profiles include updates from radar observation — [ADRR metadata (PDF)](https://www.eurocontrol.int/sites/default/files/2025-04/eurocontrol-aviation-data-repository-research-metadata.pdf) [S]
- Related papers: deviations from planned trajectories using EUROCONTROL data via SESAR ELSA (not ADRR) — [arXiv:1603.02859](https://arxiv.org/pdf/1603.02859) [S]; filed plans vs historical trajectories on Zurich–London (data source not confirmed) — [JOAS article](https://journals.open.tudelft.nl/joas/article/download/7892/6270?inline=1) [S]

### Inferences
- The ToU (four months/year) and the dashboard page (expanding to 12) differ; the dashboard likely reflects a newer expansion. Cite both with dates.

### Gaps
- No paper explicitly citing "Aviation Data Repository for Research" as its data source was verified this session.

## Q7. TAF (forecast) vs METAR (observed) archives — terms

### Takeaway
IEM offers free, no-login TAF archives since 1996 and METAR archives worldwide; its disclaimer places the materials in the public domain with attribution appreciated. NOAA ISD (METAR source) on AWS is open with attribution requested.

### Cited Findings
- IEM TAF archive from 1 January 1996; columns include valid, fx_valid, raw, sknt, drct, gust, visibility, skyc, skyl, ws_drct, ws_sknt; CSV/Excel; no login mentioned — [IEM TAF download](https://mesonet.agron.iastate.edu/request/taf.php)
- IEM disclaimer: materials "in the public domain"; "may be used freely by anyone for any lawful purpose"; "Attributing the Iowa Environmental Mesonet of Iowa State University would be appreciated."; no warranty — [IEM disclaimer](https://mesonet.agron.iastate.edu/disclaimer.php)
- Conflict: the TAF page footer reads "Copyright © 2001-2026 Iowa State University ... All rights reserved." — [IEM TAF download](https://mesonet.agron.iastate.edu/request/taf.php); vs public-domain disclaimer above.
- IEM METAR/ASOS archive: worldwide, 1900–present; sources include Unidata IDD, NCEI ISD, MADIS, NCEI GHCNh; NCEI ISD called "likely the most authoritative source" — [IEM METAR dataset info](https://mesonet.agron.iastate.edu/info/datasets/metar.html)
- NOAA ISD on AWS: NODD data are "open to the public and can be used as desired"; "NOAA requests attribution"; no implied NOAA endorsement; >35,000 stations, some from 1901 — [AWS Registry: NOAA ISD](https://registry.opendata.aws/noaa-isd)
- NCEI says GHCNh replaces ISD — [NCEI GHCNh](https://ncei.noaa.gov/products/global-historical-climatology-network-hourly) [S]
- Papers: Smith & Sherry (GMU), "Decision support tool for predicting aircraft arrival rates from weather forecasts" — TAF as SVM input to predict AAR — [NEXTOR slides 2007](https://nextor.umd.edu/files/2019/02/2007_NAS_Smith-120q77s.pdf) [S]; Cunningham et al. (Mosaic ATM, AMS 92nd Annual) tested TAF and LAMP forecasts for AAR prediction and found TAF not detailed enough for fast-changing weather — [AMS manuscript](https://ams.confex.com/ams/92Annual/webprogram/Manuscript/Paper203462/CunninghamMosaicATM_AMSManuscript_FINAL.pdf) [S]

### Inferences
- TAF vs METAR pairs, joined to BTS/ASPM delays, give a fully open "stated weather → capacity" error signal for the planner.

### Gaps
- NCEI's own ISD use-constraints page was not read.

## Q8. GTFS-realtime archives with predictions and actual arrivals (MBTA LAMP, NYC MTA, academic)

### Takeaway
No public archive pairing transit predictions with actual arrivals was confirmed. MBTA's public LAMP/Open Data files give actual events; whether any includes predictions is not documented on the pages read, and the prediction archive needs MBTA credentials. NYC MTA has no official prediction archive found.

### Cited Findings
- MBTA Open Data Portal: Rapid Transit Events ("Arrivals and departures for rapid transit lines"), Headways, Travel Times, "from 2016 to present"; LAMP "provides daily MBTA rapid transit performance data, via Parquet files"; "Use of MBTA data is governed by the MassDOT Developers License Agreement"; MBTA-Performance API retired May 13, 2024 — [MBTA performance data](https://www.mbta.com/developers/mbta-performance-data)
- performancedata.mbta.com lists GTFS archive (since 2009), Subway Performance Data, OPMI Tableau files incl. LAMP_ALL_RT_fields (no description), LAMP_RT_ALERTS; aims to make data "publicly available for any and all to use"; no license text — [MBTA LAMP](https://performancedata.mbta.com/)
- LAMP code (MIT licence): "A fuller featureset is available by connecting to the MBTA's internal s3 storage." — [mbta/lamp](https://github.com/mbta/lamp)
- prediction_loc retrieves archived MBTA prediction data; an MBTA developer reply calls the internal archive "largely deprecated" — [mbta/prediction_loc](https://github.com/mbta/prediction_loc) [S]
- NYC: MTA archive page reportedly offers monthly rollups of train location data — [gtfs-tripify tutorial](https://residentmario.github.io/gtfs-tripify/tutorial.html) [3rd]; a 2018 community hourly archive of MTA GTFS-rt — [MTA developer group](https://groups.google.com/g/mtadeveloperresources/c/aQqS_f9oYSY) [S]; dormant arrival-history experiment — [nyc-transit-archive](https://github.com/ResidentMario/nyc-transit-archive) [S]; Transitland archived RT copies need a subscription — [Transitland MBTA RT](https://www.transit.land/feeds/f-mbta~rt) [S]
- Papers: Newmark (Mineta Transportation Institute), "Assessing GTFS Accuracy": compares TripUpdate predictions with actual arrivals for five California agencies; a rider following predictions catches the bus less than three-quarters of the time — [ROSA P research brief](https://rosap.ntl.bts.gov/view/dot/77205) [S]; Denver RTD, "A Customer-Focused Methodology for Determining Prediction Accuracy Using Automatically Collected Data" (TRB 2017) — [TRID](https://trid.trb.org/view/1438861) [S]

### Inferences
- For a transit prediction-vs-actual series, the practical route is to log GTFS-rt TripUpdates live and join to MBTA's public actual events.

### Gaps
- MassDOT Developers License Agreement text was not read; LAMP_ALL_RT_fields contents not confirmed.

## Q9. Maritime AIS — reported destination/ETA vs actual arrival, public and free?

### Takeaway
Danish Maritime Authority historical AIS is free and, per third-party descriptions, includes crew-entered Destination and ETA columns that can be compared with observed arrivals. The DEBS 2018 Grand Challenge is a labeled benchmark for destination and ETA prediction, but its data location and licence were not found.

### Cited Findings
- DMA: "continuously updated historical AIS data for free"; CSV in zip files; download at http://aisdata.ais.dk/ (fetch failed: connection reset [X]) — [DMA AIS data](https://www.dma.dk/safety-at-sea/navigational-information/ais-data)
- Conditions page returned 404 [X]; search snippet: "worldwide, free, non-exclusive and otherwise unlimited user right" with credit to DMA, and no guarantee of continued availability — [DMA conditions](https://dma.dk/safety-at-sea/navigational-information/download-data/conditions-for-the-use-of-data) [S]
- Data older than 24 months may be open "for a limited period of time" — [DMA AIS data management policy](https://www.dma.dk/safety-at-sea/navigational-information/ais-data/ais-data-management-policy-) [S]
- Column list includes Draught, Destination, ETA — [SODAS data sprint slides](https://jsr-p.github.io/slides/data-sprint-feb25) [3rd]
- DEBS 2018: training AIS tuples "labeled with their destination and arrival times", Mediterranean ports — [Bodunov et al., arXiv:1810.05567](https://arxiv.org/abs/1810.05567) [S]; nearest-neighbour approach — [arXiv:1810.00096](https://arxiv.org/pdf/1810.00096) [S]

### Gaps
- DMA column schema not confirmed on an official page; US MarineCadastre AIS was not checked.

## Q10. Existing benchmarks for forecast/announcement accuracy in aviation (NASA/DrivenData)

### Takeaway
Run-way Functions (2022) and Pushback to the Future (2023) contain clear estimated-vs-actual pairs (ETDs, TFM/TBFM ETAs, LAMP forecasts vs actual runway times, pushback, configuration), but their rules restrict data use to the competition's purpose and duration and forbid redistribution. No FAA/NASA ETA-accuracy benchmark with open terms was found.

### Cited Findings
- Run-way Functions: 10 US airports, ~1 year; Fuser actual runways/times and ETDs; TFM/TBFM estimated and scheduled arrival times; MFS actual events; LAMP forecasts issued hourly, 25-hour horizon; configuration labels; "Participants must use the Data solely for the purpose and duration of the Competition."; participants agree "not to transmit, duplicate, publish, redistribute" the data — [DrivenData problem description](https://www.drivendata.org/competitions/89/competition-nasa-airport-configuration/page/420/)
- Pushback: 10 airports, ~2 years; tables etd, tfm, tbfm, standtimes (actual pushback), runways, config, lamp; label minutes_until_pushback every 15 min; same data-use and no-redistribution rules — [DrivenData problem description](https://www.drivendata.org/competitions/149/competition-nasa-airport-pushback/page/677/)
- NASA: contest opened Feb 1 and closed Apr 17, 2023; $50,000 total prize — [NASA challenge page](https://www.nasa.gov/get-involved/pushback-to-the-future-predict-pushback-time-at-us-airports/)
- Winning code must be MIT-licensed (applies to code, not data) — [DrivenData Run-way Functions](https://www.drivendata.org/competitions/89/competition-nasa-airport-configuration/page/420/)

### Inferences
- These datasets are the closest existing "stated vs realized" aviation benchmarks, but using them in a new paper after the competition may breach the "duration of the Competition" clause unless NASA/DrivenData grant permission.

### Gaps
- No post-competition public release or open licence for either dataset was found; winners' papers were not verified.
