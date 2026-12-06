# Flight-level stated information in aviation: accuracy, value under CDM, and delay propagation (prior work for a "which statements to verify" paper)

How these notes were checked (2026-12-05). Every citation's authors, year, venue and DOI were matched against Crossref, OpenAlex or Semantic Scholar records, or against the PDF itself. Each entry says how far its finding was checked:
- **[text]**: I read the finding in the full text (PDF).
- **[abs]**: the finding comes from the publisher abstract.
- **[tldr]**: only Semantic Scholar's auto-generated one-line summary was available, so treat it as weaker.
- **[meta]**: only the bibliographic record was confirmed; no finding is claimed.
- **[snippet]**: the source page exists, but the claim comes from a search-result summary of that page.

Status tags for the planned paper: **DONE** means the prior work already covers this point. **PARTIAL** means it covers part of it. **GAP** marks what is still missing. Where online and print years differ, both are given.

## 1. How accurate are filed departure times, TFMS/ETMS/ETFMS-predicted arrival times, airline ETAs/TOBTs and EDCT compliance against actual times?

### Takeaway
The data are consistent. Errors before departure (filed or airline-reported off-block or departure times, and EDCT compliance) are several times larger than airborne ETA errors, and most ETA error comes from take-off time uncertainty. The latest EUROCONTROL study, ~2M ECAC flights in 2022, states this explicitly. A 2007 FAA ETMS analysis found arrival-time error SD of about 25 min for flights not yet departed, against about 10 min for airborne flights. Airline-reported TOBTs at a French A-CDM airport had SD 19.6 min at first report and 4.4 min at the last update. Only about 69% of EWR-bound departures (10 days, late 2015) met the ±5 min EDCT window.

### Cited Findings
**FAA / US (ETMS/TFMS, EDCT, EOBT)**
- **Gilbo, E.P. & Smith, S.B. (2008). *Characterization of Uncertainty in ETMS Flight Events Predictions and its Effect on Traffic Demand Predictions*. Volpe National Transportation Systems Center report VNTSC-TFM-08-09, prepared for the FAA, July 11, 2008 [text].** — [ROSA P record](https://rosap.ntl.bts.gov/view/dot/6283)
  - Data: historical ETMS data on about 30,000 flights, 9 arrival airports and 13 en route sectors, over 4 days in 2007 (Apr 25–26, Jun 7–8). Look-ahead times run up to 3 h. Errors are reported separately for active (airborne) and proposed (not yet departed) flights.
  - Finding: arrival-time prediction error SD was "in the 10 minute range" for active flights and typically "in the 25-minute range" for proposed flights.
  - Error shape differs by status. Active-flight errors are symmetric or slightly early, while proposed-flight errors are skewed late (more likely to arrive later than predicted).
  - Time-in-sector error SD is 3–6 min, against 5–32 min for sector-entry time, depending on flight status.
  - When the predicted in-sector time was under 20 min, fewer than 50% of proposed flights predicted to be in a sector were actually there during the predicted interval.
  - Use: these per-flight error distributions feed probabilistic 15-min demand counts.
  - Status: **DONE** for measuring the accuracy of the FAA's own predictions. It does not separate airline-supplied fields from FAA-derived ones.
- **Gilbo, E. & Smith, S. (2009). "Probabilistic Prediction of Aggregate Traffic Demand Using Uncertainty in Individual Flight Predictions." AIAA Guidance, Navigation, and Control Conference [meta/tldr].** — [doi:10.2514/6.2009-6194](https://doi.org/10.2514/6.2009-6194). Uses TFMS data to show how per-flight arrival-time uncertainty becomes uncertainty in aggregate arrival counts.
  - Sector follow-up: Gilbo, E. & Smith, S.B. (2013), "Probabilistic Predictions of Air Traffic Demand for Airspace Sectors Based on Timing Predictions of Individual Flights," AIAA MST Conference [meta] — [doi:10.2514/6.2013-4601](https://doi.org/10.2514/6.2013-4601)
- **Wanke, C., Callaham, M., Greenbaum, D., Masalonis, A. (2003). "Measuring Uncertainty in Airspace Demand Predictions for Traffic Flow Management Applications." AIAA GNC Conference (MITRE) [abs].** — [doi:10.2514/6.2003-5708](https://doi.org/10.2514/6.2003-5708). Measures uncertainty in sector demand predictions under operational conditions, noting it "is typically not quantified" in TFM decision support. I did not retrieve the numbers.
- **Mueller, E. & Chatterji, G. (2002). "Analysis of Aircraft Arrival and Departure Delay Characteristics." AIAA ATIO 2002 [abs].** — [doi:10.2514/6.2002-5866](https://doi.org/10.2514/6.2002-5866)
  - Data: 10 major US airports, 21 days, Post Operations Evaluation Tool (POET) database.
  - Finding: departure delay is better fit by a Poisson distribution; en route and arrival delays fit a Normal distribution. Motivation: probabilistic demand prediction.
- **Tu, Y., Ball, M.O., Jank, W.S. (2008). "Estimating Flight Departure Delay Distributions—A Statistical Approach With Long-Term Trend and Short-Term Pattern." *Journal of the American Statistical Association* 103(481):112–125 [abs from 2006 SSRN version].** — [doi:10.1198/016214507000000257](https://doi.org/10.1198/016214507000000257)
  - Model: nonparametric daily and seasonal trend plus a mixture-distribution residual (global EM). Purpose: a strategic departure-delay distribution model for congestion prediction.
- **Yoo, H.-S., Mohlenbrink, C., Brasil, C., Buckley, N., Globus, A., Smith, N.M., Lee, P.U. (2016). "Required Time of Arrival as a Control Mechanism to Mitigate Uncertainty in Arrival Traffic Demand Management." 2016 IEEE/AIAA 35th DASC [text].** — [doi:10.1109/dasc.2016.7778013](https://doi.org/10.1109/dasc.2016.7778013); PDF on [NTRS 20190000235](https://ntrs.nasa.gov/citations/20190000235)
  - Data: departures inbound to EWR on 10 sampled days in Nov–Dec 2015.
  - Finding: "only about 69%" of departures from outside the TBFM region complied with the ±5-min EDCT window.
  - About 85% of departures inside the TBFM region complied with the tighter TBFM window (2 min early, 1 min late).
  - The paper names departure error as "one of the major sources" of arrival demand uncertainty.
  - Status: **DONE** for EDCT non-compliance as a fact. It is a single-airport snapshot.
- **Badrinath, S., Balakrishnan, H., Joback, E., Reynolds, T.G. (2020). "Impact of Off-Block Time Uncertainty on the Control of Airport Surface Operations." *Transportation Science* 54(4):920–943 [abs].** — [doi:10.1287/trsc.2019.0957](https://doi.org/10.1287/trsc.2019.0957)
  - Data: EWR, DFW and CLT. The paper characterises the uncertainty of airline-published EOBTs, noting they "are known to be inaccurate", then runs a parametric analysis of departure-metering benefit against EOBT error.
  - Finding: current EOBT uncertainty causes "a 50% reduction in benefits at some airports" compared with no uncertainty.
  - Earlier conference version: Badrinath, Balakrishnan, Clemons, Reynolds (2018), AIAA ATIO [meta] — [doi:10.2514/6.2018-4242](https://doi.org/10.2514/6.2018-4242)
  - Status: **DONE/PARTIAL**. This is the closest US paper that both measures airline-statement error and values it inside an optimiser. It stays at one airport surface, with no network propagation and no choice of which flights to verify.

**Europe (EUROCONTROL ETFMS, A-CDM TOBT)**
- **Dalmau, R., Trzmiel, A., Kirby, S. (2025). "Combining Machine Learning Models to Improve Estimated Time of Arrival Predictions." *European Journal of Transport and Infrastructure Research* 25(1):45–66 (SESAR Innovation Days 2023 special issue) [text].** — [doi:10.59490/ejtir.2025.25.1.7488](https://doi.org/10.59490/ejtir.2025.25.1.7488)
  - Baseline analysis: ETFMS ETA accuracy over 6 months of 2022 (Jan–Mar and Jun–Aug), flights to and from the 50 busiest ECAC airports, about 2M intra-ECAC flights.
  - The ETA made at initial flight plan submission (IFP, typically 3–9 h before take-off) is much worse than the ETA at first system activation (just after take-off). The authors conclude "most of the current ETA prediction error is attributable to the take-off time uncertainty."
  - Model: PETA combines three sub-models, *Knock-on* (reactionary delay from unrealistic available turnaround time), *FADE* (how ATFM delay evolves) and *AirborneTime*.
  - Result: PETA beats ETFMS in about two-thirds of predictions. When it is better, the mean/median improvement is 14/7 min; when it is worse, the mean/median deterioration is 7/4 min. It works best 2–6 h before departure.
  - Knock-on cuts mean off-block time error from 10.3 to 6.6 min (~30%).
  - The baseline's error is largest for ATFM delay, then reactionary delay, then airborne time.
  - The authors hypothesise that errors grow with the number of legs in a rotation.
  - They state that monetising ETA error "falls outside of the scope". Data are confidential.
  - Status: **DONE** for European ETA error decomposition; **GAP** on the value of reducing error.
- **Dalmau, R., Ballerini, F., Naessens, H., Belkoura, S., Wangnick, S. (2021). "An explainable machine learning approach to improve take-off time predictions." *Journal of Air Transport Management* 95:102090 [abs].** — [doi:10.1016/j.jairtraman.2021.102090](https://doi.org/10.1016/j.jairtraman.2021.102090)
  - Setting: EUROCONTROL Maastricht UAC. Take-off times come from ETFMS, and aircraft "do not always take-off at the times reported by this system."
  - Finding: the earlier model reduced take-off time prediction error by 30% one hour before EOBT. This paper extends the prediction back to receipt of the initial flight plan.
- **Mori, R. (2024). "Prediction of Off-Block Time Distribution for Departure Metering." *Journal of Air Transportation* 32(3):122–129 [text, accepted manuscript].** — [doi:10.2514/1.d0359](https://doi.org/10.2514/1.d0359); [Kobe repository copy](https://hdl.handle.net/20.500.14094/0100488623)
  - Data: one French two-runway A-CDM airport, January 2018, more than 3,000 departures, with the full TOBT update histories plus SOBT, AOBT, ATOT and EXOT.
  - The first TOBT is usually reported about 35 min before TOBT.
  - For the first TOBT, SD of (AOBT − TOBT) is 19.6 min, and 5.0% of aircraft go off-block more than 30 min after TOBT. Excluding errors over 20 min, the SD is still 7.2 min.
  - For the latest TOBT, the SD is 4.4 min, against about 1 min per hour of flight for en route flight-time prediction. Both distributions are right-skewed.
  - Earlier work by the same author: TOBT SD more than 5 min, EXOT SD about 2 min.
  - Key idea: the *update history* of a reported TOBT predicts how reliable it is, since frequent updates signal low reliability. A neural network predicts a Johnson-SU distribution of TOBT, which improves TSAT assignment in simulation.
  - Status: **PARTIAL**. This is the closest "how reliable is this airline statement" model, but it is passive (no verification action) and stays at a single airport.
  - Earlier version: Mori, R. (2021), "Off-block Time Prediction Using Operators' Prediction History," 2021 IEEE/AIAA 40th DASC [meta] — [doi:10.1109/dasc52595.2021.9594354](https://doi.org/10.1109/dasc52595.2021.9594354)
- EUROCONTROL A-CDM Impact Assessment (2016): take-off time SD fell from an average of 14 min to about 7 and 5 min at the sequencing and off-block milestones (details under Q2). — [EUROCONTROL PDF](https://www.eurocontrol.int/archive_download/all/node/10374)

**Machine-learning ETA and delay-prediction error baselines**
- **Wang, Z., Liang, M., Delahaye, D. (2018). "A hybrid machine learning model for short-term estimated time of arrival prediction in terminal manoeuvring area." *Transportation Research Part C* 95:280–294 [abs].** — [doi:10.1016/j.trc.2018.07.019](https://doi.org/10.1016/j.trc.2018.07.019)
  - Model: PCA plus clustering (DBSCAN/K-means++) plus a multi-cell neural network for TMA ETA, built on real 4D trajectory data. MCNN with DBSCAN performs best. I did not retrieve error values.
- **Achenbach, A. & Spinler, S. (2018). "Prescriptive analytics in airline operations: Arrival time prediction and cost index optimization for short-haul flights." *Operations Research Perspectives* 5:265–279 [abs].** — [doi:10.1016/j.orp.2018.08.004](https://doi.org/10.1016/j.orp.2018.08.004)
  - Data: a European network carrier, arrivals at two hubs. Arrival-time prediction is combined with a cost-index (speed) decision.
  - Finding: a high cost index has limited effect on gate arrival time on short-haul flights.
- **Industry claim, not peer reviewed:** GE Flight Quest (Kaggle, with Alaska Airlines, 2013). GE says the winning algorithms gave about a 40% improvement over an industry benchmark of about 7 minutes average error in predicted arrival time. — [GE press release](https://www.ge.com/news/press-releases/ge-and-partners-alaska-airlines-and-ochsner-health-system-announce-winners)
  - A related peer-reviewed paper exists, Takács, G. (2014), "Predicting flight arrival times with a multistage model," IEEE International Conference on Big Data, pp. 78–84 [meta only; content not read] — [doi:10.1109/bigdata.2014.7004435](https://doi.org/10.1109/bigdata.2014.7004435)
- **Rebollo, J.J. & Balakrishnan, H. (2014). "Characterization and prediction of air traffic delays." *Transportation Research Part C* 44:231–241 [tldr].** — [doi:10.1016/j.trc.2014.04.007](https://doi.org/10.1016/j.trc.2014.04.007). Network-level delay classification and regression, studying how prediction performance changes with threshold and forecast horizon.
- **Carvalho, L., Sternberg, A., Maia Gonçalves, L., Cruz, A.B., Soares, J.A., Brandão, D., Carvalho, D., Ogasawara, E. (2021). "On the relevance of data science for flight delay research: a systematic review." *Transport Reviews* 41(4):499–528 [meta].** — [doi:10.1080/01441647.2020.1861123](https://doi.org/10.1080/01441647.2020.1861123). A survey of flight delay prediction work.

### Inferences
- Error is concentrated *before departure* and in airline-held information: the turnaround/TOBT, the departure time and EDCT compliance. Airborne ETA error is small, around 1 min per flight hour. So the statements with the most room for verification value are pre-departure statements: TOBT/EOBT updates, delay notices, filed departure times, cancellation and substitution intents. Once a flight is airborne, an ETA adds little uncertainty.
- Error is skewed late (Volpe 2008 for proposed flights; Mori 2024 for TOBT). A planner should therefore expect statements to be optimistic rather than unbiased.
- Error shrinks as the event approaches: ipe-k falls with k (Ball et al. 2000, Q2); first versus latest TOBT is 19.6 versus 4.4 min SD. This gives a natural "wait versus verify now" trade-off.
- Usable priors for an error model: SD of about 25 min (US, pre-departure arrival time, 2007); 19.6 → 4.4 min (TOBT, first → latest); mean off-block error 10.3 min (ETFMS reactionary component); about 31% of EWR-bound flights outside their EDCT window.

### Gaps
- I found no recent (post-2010) peer-reviewed US study that publishes TFMS ETA error versus actual times broken out by flight state. NASA ATD-2 and TBFM ETA-accuracy reports surfaced in searches, but I did not read or verify them.
- I found no head-to-head peer-reviewed comparison of *airline-provided* ETAs against ANSP ETAs against actual times.
  - The GE Flight Quest 40% figure is a press claim.
  - ADS-B/OpenSky ML ETA papers report errors of a few minutes, but I did not verify them (e.g. a 2024 *Journal of Supercomputing* LSTM paper surfaced in search; not checked).
- Not verified, so not cited: Tielrooij et al. (2015, ATM Seminar) on arrival-time uncertainty; Glina et al. (tree ensembles for landing time); De Falco (SESAR Innovation Days 2023) on a probabilistic TOBT model.
- No source gives error statistics for *declared substitutions or cancellations*, i.e. how often a declared cancellation is reversed or a substitution is not flown as declared.

## 2. What is the measured value, accuracy and timeliness of airline-reported information under CDM (GDP information sharing, cancellations, A-CDM TOBT)?

### Takeaway
The classic CDM evidence (Ball et al. 2000) shows that airline data feeds measurably improved departure-time prediction and moved cancellation notices about 77–93 min earlier. Compression recovered about 12.7% of planned GDP delay, and United reported 25% fewer precautionary cancellations, worth $1.5M.

A-CDM evidence (EUROCONTROL 2016) shows large predictability gains. It also documents *strategic misreporting*: operators withhold TOBT updates or post optimistic early TOBTs. Airports counter this with an "Aircraft Ready Check" and TSAT-adherence rules, which is in effect a verification mechanism.

Theory (Schummer & Vohra 2013; Schummer & Abizada 2017) studies airlines' incentives to report cancellations and delays truthfully. None of these works chooses *which* reports to verify.

### Cited Findings
**Classic CDM (US GDP)**
- **Wambsganss, M. (1996). "Collaborative Decision Making through Dynamic Information Transfer." *Air Traffic Control Quarterly* 4(2):109–125 [meta].** — [doi:10.2514/atcq.4.2.109](https://doi.org/10.2514/atcq.4.2.109). The founding statement of the CDM concept.
- **Ball, M.O., Hoffman, R.L., Knorr, D., Wetherly, J., Wambsganss, M. (2000). "Assessing the Benefits of Collaborative Decision Making in Air Traffic Management." 3rd USA/Europe ATM R&D Seminar, Napoli, 13–16 June 2000 [text].** — [NEXTOR PDF](https://nextor.umd.edu/files/2019/02/2003_JPO_UMD_Benefits-CDM-in-ATM-16h9lc9.pdf)
  - Data: airline data feeds (AA, CO, DL, NW, WN, TW, UA, US) merged into the "CDM String", SFO/EWR, January 1997 to mid-1999.
  - *Departure-prediction accuracy* uses the Integrated Predictive Error (ipe-k) metric. On GDP days, the cumulative-average ipe-6 fell by 3.40 min per flight at SFO and 5.58 min at EWR, Jan 1998 to Jun 1999.
  - Raw monthly ipe-6 on GDP days: SFO 28.82 → 26.02 min, EWR 25.46 → 22.33 min.
  - Error falls as departure approaches. The authors expect GDP-day error never to reach non-GDP levels, because "both FAA and air carrier manipulations of departure schedules" add unpredictability.
  - *Cancellation timeliness*, base time = original ETD:
    - With a 0-min ETMS time-out, the average notice without CDM came 29 min *after* the original ETD, and with CDM 48 min *before*, a 77-min gain.
    - With a more realistic 120-min time-out, the figures were 49 min after versus 44 min before, a 93-min gain.
    - The gain came from airlines' direct "fx" cancellation messages, often sent hours in advance.
    - Caveat: the paper describes the Figure 2 data as SFO but then calls the 77-min figure "at EWR", an internal inconsistency.
  - *Compression*: 1,385 cycles at 21 airports in 539 GDPs (Jan 20, 1998 to Jul 15, 1999). Planned-delay reduction ranged from 7.5% (ATL) to 18.2% (BOS), averaging 12.7%; total 3,165,925 min, roughly half attributable to inter-airline swapping.
  - *Airline decisions*: United twice used CDM information to cut anticipatory GDP cancellations by 25% (about $1.5M). United also estimated 11,000 min ($3–4M) saved in the first 1.5 months.
  - At STL, fresher airline data (daily download) went with fewer near-term GDP cancellations.
  - Status: **DONE** for "information sharing has value", measured in aggregate. **GAP**: no per-flight value, and no verification.
- **Chang, K., Howard, K., Oiesen, R., Shisler, L., Tanino, M., Wambsganss, M.C. (2001). "Enhancements to the FAA Ground-Delay Program Under Collaborative Decision Making." *Interfaces* 31(1):57–76 [abs].** — [doi:10.1287/inte.31.1.57.9689](https://doi.org/10.1287/inte.31.1.57.9689). Describes the GDP rebuild: real-time data exchange, ration-by-schedule plus compression, and the FSM software. It responds to traffic managers who "sometimes lacked current data and a common situational awareness."
- **Ball, M.O., Chen, C.-Y., Hoffman, R., Vossen, T. (2001). "Collaborative Decision Making in Air Traffic Management: Current and Future Research Directions." In *New Concepts and Methods in Air Traffic Management* (Transportation Analysis), Springer, pp. 17–30 [meta].** — [doi:10.1007/978-3-662-04632-6_2](https://doi.org/10.1007/978-3-662-04632-6_2)
- **Vossen, T.W.M. & Ball, M.O. (2006). "Slot Trading Opportunities in Collaborative Ground Delay Programs." *Transportation Science* 40(1):29–43 [abs].** — [doi:10.1287/trsc.1050.0121](https://doi.org/10.1287/trsc.1050.0121). Mediated slot trading via an integer program; substantially improves airlines' ability to optimise their internal costs.
  - Companion paper: Vossen, T. & Ball, M. (2006), "Optimization and mediated bartering models for ground delay programs," *Naval Research Logistics* 53(1):75–90 [abs] — [doi:10.1002/nav.20123](https://doi.org/10.1002/nav.20123)
- **Schummer, J. & Vohra, R.V. (2013). "Assignment of Arrival Slots." *American Economic Journal: Microeconomics* 5(2):164–185 [abs].** — [doi:10.1257/mic.5.2.164](https://doi.org/10.1257/mic.5.2.164)
  - Finding: the FAA's Compression algorithm is incentive compatible but fails a form of property rights. An alternative mechanism that respects property rights "may fail the incentive to vacate unusable landing slots", i.e. the incentive to report cancellations.
- **Schummer, J. & Abizada, A. (2017). "Incentives in landing slot problems." *Journal of Economic Theory* 170:29–55 [tldr].** — [doi:10.1016/j.jet.2017.04.003](https://doi.org/10.1016/j.jet.2017.04.003)
  - Model: airlines' incentives to *report* delay and cancellation information and to carry out cancellations, which create positive spillovers for other flights. Gives mechanisms that satisfy incentive properties as far as FAA design constraints allow.
  - Status: **DONE (theory)** for truthful reporting through mechanism design. **GAP**: no costly verification or auditing.
- **Xiong, J. & Hansen, M. (2009). "Value of Flight Cancellation and Cancellation Decision Modeling: Ground Delay Program Postoperation Study." *Transportation Research Record* 2106:83–89 [abs + project page].** — [doi:10.3141/2106-10](https://doi.org/10.3141/2106-10)
  - Data: GDP post-operation data, used to infer the value of a cancellation in delay minutes. The Berkeley ITS summary says airlines will cancel a flight if doing so saves about 100 min of delay on their other GDP flights. — [ITS Berkeley page](https://its.berkeley.edu/node/6090)
- **Xiong, J. & Hansen, M. (2013). "Modelling airline flight cancellation decisions." *Transportation Research Part E* 56:64–80 [meta; finding snippet].** — [doi:10.1016/j.tre.2013.05.003](https://doi.org/10.1016/j.tre.2013.05.003)
  - Model: binary choice models of dispatcher cancellations under GDP. Larger, fuller, less frequent, shorter-distance and spoke-bound flights are less likely to be cancelled, and airlines differ. — [ITS Berkeley page](https://its.berkeley.edu/node/6091)
- **Taylor, C., Tien, S.-L., Vargo, E., Wanke, C. (2021). "Strategic Flight Cancellation Under Ground Delay Program Uncertainty." *Journal of Air Transportation* 29(1):5–15 (MITRE) [abs].** — [doi:10.2514/1.d0178](https://doi.org/10.2514/1.d0178)
  - Model: a scenario tree built from an ensemble forecast, optimising both when and which flights to cancel. Planning for later adaptation lets lower costs be incurred earlier, under more uncertainty, than a single-decision-point plan.
- **Liu, K. & Hansen, M. (2024). "Excess Delay and Wasted Slots from Ground Delay Programs: Measurement and Causal Analysis." SSRN preprint [meta; content snippet only, not peer reviewed].** — [doi:10.2139/ssrn.4953228](https://doi.org/10.2139/ssrn.4953228)
  - The search summary names gate-out/taxi-out time variation, rate setting and revisions, and GDP duration as drivers of GDP excess delay. A related arXiv version appeared in search ([arXiv:2405.11211](https://arxiv.org/abs/2405.11211)); not checked.

**Value of predictability / earlier information in GDP planning**
- **Liu, Y. & Hansen, M. (2016; online 2015). "Incorporating Predictability Into Cost Optimization for Ground Delay Programs." *Transportation Science* 50(1):132–149 [abs].** — [doi:10.1287/trsc.2015.0594](https://doi.org/10.1287/trsc.2015.0594)
  - Model: extra cost premiums for unplanned delay and for planned-but-unincurred delay.
  - Finding: the optimal planned capacity-recovery time ranges from the 33rd to the 87th percentile, depending on the premiums. Valuing unpredictability saves up to 13% (SFO case).
- **Ball, M.O., Hoffman, R., Mukherjee, A. (2010). "Ground Delay Program Planning Under Uncertainty Based on the Ration-by-Distance Principle." *Transportation Science* 44(1):1–14 [abs].** — [doi:10.1287/trsc.1090.0289](https://doi.org/10.1287/trsc.1090.0289)
  - Finding: ration-by-distance minimises expected delay under stated assumptions but has equity problems, so the paper proposes a constrained version.
  - Relevance: it shows that *where* a flight sits (its distance, i.e. its exposure to forecast revisions) matters for allocation under uncertainty.
- **Mukherjee, A. & Hansen, M. (2007). "A Dynamic Stochastic Model for the Single Airport Ground Holding Problem." *Transportation Science* 41(4):444–456 [abs].** — [doi:10.1287/trsc.1070.0210](https://doi.org/10.1287/trsc.1070.0210). A dynamic stochastic IP whose ground delays are revised as weather forecasts update.
- **Liu, P.B., Hansen, M., Mukherjee, A. (2008). "Scenario-based air traffic flow management: From theory to practice." *Transportation Research Part B* 42(7–8):685–702 [tldr].** — [doi:10.1016/j.trb.2008.01.002](https://doi.org/10.1016/j.trb.2008.01.002). Most US airports' capacity profiles fall into a few scenarios that form scenario trees. Note the uncertainty here is about *capacity*, not flight-level statements.

**Airport CDM (Europe): TOBT accuracy and strategic reporting**
- **EUROCONTROL (2016). *A-CDM Impact Assessment — Final Report*, March 2016 (by Atlas Chase / S. Pickup for EUROCONTROL; steered by D. Huet and D. Booth) [text].** — [EUROCONTROL PDF](https://www.eurocontrol.int/archive_download/all/node/10374)
  - Scope: 17 fully implemented CDM airports.
  - Local benefits: taxi-out savings of 0.25–3 min per departure; schedule adherence improved by 0.5–2 min per flight; "take-off time predictability" improved by up to 85% in adverse conditions.
  - Network benefits: take-off accuracy SD fell from 14 min to about 7 / 5 min at the sequencing / off-block milestones.
    - About 60% of the flights through a sector must come from CDM or advanced-tower airports to reliably reduce over-deliveries.
    - En route capacity rises 2% with 2–3 more integrated airports, peaking at +3.5% once the top 50 airports send DPI.
  - Economics: return on investment in 18 months; cost-benefit ratio of 7 over 10 years.
  - *TOBT update culture* (§5.3): aircraft operators "would sometimes prefer that a TOBT update was not made when a delay becomes apparent", especially for regulated flights. Handlers' four reasons for not updating are (1) fear of attracting an ATFM regulation, (2) extra TSAT delay, (3) sequence penalties, and (4) explicit OCC instructions, e.g. to keep the option of a tail swap.
  - *Optimistic reporting* (§5.3.1): "early or overly optimistic TOBT updates are still practised by some airlines to force a better position in the pre-departure sequence."
  - *Countermeasures*: an Aircraft Ready Check before start-up (Italian CDM airports), start-up within a TOBT ±5-min window, and suspension of flights that miss their TSAT window.
  - Status: **DONE** for documenting biased and strategic reporting and real-world verification-like checks. **GAP**: no model of when such checks pay off.
- **Okwir, S., Ulfvengren, P., Angelis, J., Ruiz, F., Núñez Guerrero, Y.M. (2017). "Managing turnaround performance through Collaborative Decision Making." *Journal of Air Transport Management* 58:183–196 [meta].** — [doi:10.1016/j.jairtraman.2016.10.008](https://doi.org/10.1016/j.jairtraman.2016.10.008)
- **Corrigan, S., Mårtensson, L., Kay, A., Okwir, S., Ulfvengren, P., McDonald, N. (2015). "Preparing for Airport Collaborative Decision Making (A-CDM) implementation: an evaluation and recommendations." *Cognition, Technology & Work* 17(2):207–218 [meta].** — [doi:10.1007/s10111-014-0295-x](https://doi.org/10.1007/s10111-014-0295-x)
- **Groppe, M. (2011). *Influences on aircraft target off-block time prediction accuracy*. PhD thesis, Cranfield University [snippet].** — [Cranfield repository](https://dspace.lib.cranfield.ac.uk/handle/1826/7277). The search summary says experiments found TOBT prediction could improve by about 8 min if information were shared cooperatively 10 min before turnaround start. Thesis not read; treat as unverified detail.
- Mori (2024) and Badrinath et al. (2020): see Q1. The first models the reliability of airline-reported TOBT from its update history; the second shows that EOBT error removes up to 50% of metering benefit.

### Inferences
- Under CDM, information is valuable in two ways:
  1. *Timing*: cancellations known 77–93 min earlier let compression reuse the freed slots.
  2. *Accuracy*: departure-time error falls, and fewer ghost or pop-up demand errors occur.
- The measured value is aggregate (minutes per GDP, dollars per airline), never per statement or per flight.
- The literature already accepts that airline statements can be *strategically* wrong, not only noisy. Ball et al. (2000) note schedule "manipulations"; EUROCONTROL (2016) documents withheld and optimistic TOBTs; Schummer & Abizada (2017) model incentives.
  - Real systems answer with blanket rules (ready checks for everyone, TSAT windows, compression's built-in incentives), not with *selective, cost-aware* verification. This is a clear opening for the planned paper.
- Xiong & Hansen's ~100 min threshold for cancelling gives a rough scale for what a *declared* cancellation is worth to other flights in the same GDP.

### Gaps
- I found no paper that measures the accuracy of airline *substitution* messages (SCS) or of declared cancellations that are later reversed.
- No recent post-2010 US CDM data quality audit was found. The FAA's own CDM data-quality metrics are not in the peer-reviewed literature I could verify.
- Corrigan et al. (2015) and Okwir et al. (2017) are confirmed by bibliographic record only; I did not read their findings on TOBT updating behaviour.
- EUROCONTROL publishes yearly TOBT/TSAT adherence indicators (Performance Review Reports), but I did not pull exact figures.

## 3. Delay propagation in airline networks: empirical and model-based work, and whether any of it identifies which link or flight matters most

### Takeaway
Propagation is large. BTS classes about 40% of US delay minutes as "late-arriving aircraft" (2010–2019).

The modelling families are:
- **Analytical / queueing:** Pyrgiotis et al. 2013
- **Econometric:** Kafle & Zou 2016
- **Stochastic network:** Arıkan et al. 2013
- **Network science / Granger causality:** Fleurquin et al. 2013; Du et al. 2018; Zanin et al. 2017
- **Graph signal processing and deep learning:** Li et al. 2021; Cai et al. 2022

Several works rank "critical" airports, flights or connections:
- Arıkan et al. 2013: bottleneck airports and bottleneck flights within a rotation.
- Chauhan et al. 2023: disruptive flights and connections; passenger connections are the most disruptive type.
- Fleurquin et al. 2013: passenger and crew connectivity is the main internal driver.
- Du et al. 2018: the "culprit" airports change daily.
- Zanin et al. 2017: small and regional airports drive propagation in China.

Every one of these ranks *delay impact*. None ranks the *value of information* about a flight.

### Cited Findings
**Magnitude**
- BTS defines "late-arriving aircraft" as a previous flight with the same aircraft arriving late, so the present flight departs late. Its delay-cause graphic says this category's share of delay stayed around 40% from 2010 to 2019 [snippet]. — [BTS delay-cause graphic](https://www.bts.gov/browse-statistical-products-and-data/info-gallery/percent-flight-delay-delay-cause); [BTS Pocket Guide 2017 table](https://www.bts.gov/archive/publications/pocket_guide_to_transportation/2017/5_performance/table5_4_text)
- **Beatty, R., Hsu, R., Berry, L., Rome, J. (1999). "Preliminary Evaluation of Flight Delay Propagation through an Airline Schedule." *Air Traffic Control Quarterly* 7(4):259–270 [abs].** — [doi:10.2514/atcq.7.4.259](https://doi.org/10.2514/atcq.7.4.259). Introduces the *delay multiplier*, evaluated with American Airlines data, as a simple measure of how an initial delay spreads through a schedule.

**Empirical and model families (US BTS tail-number data and others)**
- **AhmadBeygi, S., Cohn, A., Guan, Y., Belobaba, P. (2008). "Analysis of the potential for delay propagation in passenger airline networks." *Journal of Air Transport Management* 14(5):221–236 [meta; content snippet].** — [doi:10.1016/j.jairtraman.2008.04.010](https://doi.org/10.1016/j.jairtraman.2008.04.010)
  - Data: two US carriers, one legacy hub-and-spoke and one low-fare. Studies propagation trees against planned slack in aircraft and crew connections, and confirms or rejects commonly held beliefs about propagation. — [IDEAS](https://ideas.repec.org/a/eee/jaitra/v14y2008i5p221-236.html)
- **Pyrgiotis, N., Malone, K.M., Odoni, A. (2013; online 2011). "Modelling delay propagation within an airport network." *Transportation Research Part C* 27:60–75 [tldr].** — [doi:10.1016/j.trc.2011.05.017](https://doi.org/10.1016/j.trc.2011.05.017). An analytical queueing and network-decomposition model of delay propagation across a large network of major airports. It shows often counterintuitive ways delays propagate. The model name and airport count were not checked in the full text.
- **Fleurquin, P., Ramasco, J.J., Eguíluz, V.M. (2013). "Systemic delay propagation in the US airport network." *Scientific Reports* 3:1159 [abs].** — [doi:10.1038/srep01159](https://doi.org/10.1038/srep01159)
  - Data: US performance data. Defines network-congestion metrics and gives a model that reproduces the observed US delay-propagation patterns.
  - Findings: there is a "non-negligible risk of systemic instability even under normal operating conditions." Passenger and crew connectivity is the most relevant internal factor in delay spreading.
  - Follow-up: Fleurquin, Ramasco, Eguíluz (2014), "Characterization of Delay Propagation in the US Air-Transportation Network," *Transportation Journal* 53(3):330–344 (2010 data; aircraft rotations) [abs] — [doi:10.5325/transportationj.53.3.0330](https://doi.org/10.5325/transportationj.53.3.0330)
- **Campanelli, B., Fleurquin, P., Arranz, A., Etxebarria, I., Ciruelos, C., Eguíluz, V.M., Ramasco, J.J. (2016). "Comparing the modeling of delay propagation in the US and European air traffic networks." *Journal of Air Transport Management* 56:12–18 [tldr].** — [doi:10.1016/j.jairtraman.2016.03.017](https://doi.org/10.1016/j.jairtraman.2016.03.017). First-come-first-served handling produces more congestion than an ATFM slot-priority system.
- **Ciruelos, C., Arranz, A., Etxebarria, I., Peces, S., Campanelli, B., Fleurquin, P., Eguíluz, V.M., Ramasco, J.J. (2015). "Modelling delay propagation trees for scheduled flights." 11th USA/Europe ATM R&D Seminar, Lisbon [snippet].** — [IFISC page](https://ifisc.uib-csic.es/jramasco/text/ATMseminar-2015.html). An agent-based model (EUROCONTROL TREE project) with slot reallocation and swapping, which reproduces the European congested-airport cluster.
- **Kafle, N. & Zou, B. (2016). "Modeling flight delay propagation: A new analytical-econometric approach." *Transportation Research Part B* 93:520–542 [abs via IDEAS].** — [doi:10.1016/j.trb.2016.08.012](https://doi.org/10.1016/j.trb.2016.08.012); [IDEAS](https://ideas.repec.org/a/eee/transb/v93y2016ipap520-542.html)
  - Model: an analytical model with schedule buffers and turnaround time splits each aircraft's daily flight sequence into propagated and newly formed delay. A Heckman two-step discrete-continuous model then estimates what drives propagation.
  - Output: how much propagated delay each minute of new delay generates, for the system, by airport and by airline.
- **Arıkan, M., Deshpande, V., Sohoni, M. (2013). "Building Reliable Air-Travel Infrastructure Using Empirical Data and Stochastic Models of Airline Networks." *Operations Research* 61(1):45–64 [abs].** — [doi:10.1287/opre.1120.1146](https://doi.org/10.1287/opre.1120.1146)
  - Model: stochastic models of intrinsic travel time and its propagation, built from public data. Three robustness measures for airline networks.
  - The paper explicitly asks "Which are the bottleneck airports… (airports that cause most delay propagation)?" and "Which flight in an aircraft rotation is a bottleneck flight (and, hence, deserves managerial attention)?"
  - Status: **closest to "which link matters"**, but it targets capacity and schedule investment, not information.
- **Deshpande, V. & Arıkan, M. (2012). "The Impact of Airline Flight Schedules on Flight Delays." *Manufacturing & Service Operations Management* 14(3):423–440 [tldr].** — [doi:10.1287/msom.1120.0379](https://doi.org/10.1287/msom.1120.0379). A newsvendor model of scheduled block time; airlines systematically "underemphasize" delays.
- **Churchill, A.M., Lovell, D.J., Ball, M.O. (2010). "Flight Delay Propagation Impact on Strategic Air Traffic Flow Management." *Transportation Research Record* 2177:105–113 [abs partial].** — [doi:10.3141/2177-13](https://doi.org/10.3141/2177-13). Examines propagation over several years, in space and time, for strategic TFM planning.
- **Wu, C.-L. (2005). "Inherent delays and operational reliability of airline schedules." *Journal of Air Transport Management* 11(4):273–282 [meta].** — [doi:10.1016/j.jairtraman.2005.01.005](https://doi.org/10.1016/j.jairtraman.2005.01.005)
- **Wong, J.-T. & Tsai, S.-C. (2012). "A survival model for flight delay propagation." *Journal of Air Transport Management* 23:5–11 [meta].** — [doi:10.1016/j.jairtraman.2012.01.016](https://doi.org/10.1016/j.jairtraman.2012.01.016)
- **Hao, L., Hansen, M., Zhang, Y., Post, J. (2014). "New York, New York: Two ways of estimating the delay impact of New York airports." *Transportation Research Part E* 70:245–260 [tldr].** — [doi:10.1016/j.tre.2014.07.004](https://doi.org/10.1016/j.tre.2014.07.004). Estimates the three NY airports' NAS-wide delay impact with an econometric model and with the FAA's SWAC simulation.

**Network-science, causality and centrality: "which node or link matters"**
- **Du, W.-B., Zhang, M.-Y., Zhang, Y., Cao, X.-B., Zhang, J. (2018). "Delay causality network in air transport systems." *Transportation Research Part E* 118:466–476 [abs].** — [doi:10.1016/j.tre.2018.08.014](https://doi.org/10.1016/j.tre.2018.08.014)
  - Method: a Granger-causality network of airports.
  - Findings: only about a quarter of airports took part in propagation during the peak period. Large airports affected by many upstream airports affect fewer downstream ones. "The culprits of delay propagation… are not a fixed set of airports; instead, they vary daily."
- **Zanin, M., Belkoura, S., Zhu, Y. (2017). "Network analysis of Chinese air transport delay propagation." *Chinese Journal of Aeronautics* 30(2):491–499 [abs].** — [doi:10.1016/j.cja.2017.01.012](https://doi.org/10.1016/j.cja.2017.01.012). Granger causality on Chinese data: delays propagate mostly from small and regional airports and through turboprop flights. The authors suggest including small airports in CDM.
- **Chauhan, V.K., Ledwoch, A., Brintrup, A., Herrera, M., Giannikas, V., Stojkovic, G., McFarlane, D. (2023). "Network science approach for identifying disruptive elements of an airline." *Data Science and Management* 6(2):110–121 [abs].** — [doi:10.1016/j.dsm.2023.04.001](https://doi.org/10.1016/j.dsm.2023.04.001)
  - Data: one operating airline's schedule and historical operations. The network has flights as nodes and connections as edges, and the study ranks the most disruptive airports, flights, connections and connection types.
  - Findings:
    - Elements flagged as disruptive from the schedule (potential) are also disruptive in the historical data (actual).
    - Small-world structure: delay can reach any part of the network "with a minimum of four delayed flights."
    - Passenger connections are the most disruptive connection type.
  - Status: **closest flight- and link-level criticality ranking.**
- **Sathanur, A.V., Sripimonwan, B., Halappanavar, M., Chatterjee, S., Ganguly, A., Clark, K. (2019). "Identification of Critical Airports from the Perspective of Delay and Disruption Propagation in Air Travel Networks." 2019 IEEE International Symposium on Technologies for Homeland Security (HST) [meta; snippet: influence maximization on FAA data].** — [doi:10.1109/hst47167.2019.9032999](https://doi.org/10.1109/hst47167.2019.9032999)
- **Gopalakrishnan, K., Balakrishnan, H., Jordan, R. (2016). "Clusters and communities in air traffic delay networks." 2016 American Control Conference, pp. 3782–3788 [abs].** — [doi:10.1109/acc.2016.7525502](https://doi.org/10.1109/acc.2016.7525502). Clusters NAS delay states (OD-weighted directed graphs) using in- and out-degree, eigenvector centrality and hub/authority scores.
- **Li, M.Z., Gopalakrishnan, K., Pantoja, K., Balakrishnan, H. (2021). "Graph Signal Processing Techniques for Analyzing Aviation Disruptions." *Transportation Science* 55(3):553–573 [abs].** — [doi:10.1287/trsc.2020.1026](https://doi.org/10.1287/trsc.2020.1026). Spectral and graph-signal methods find outlier spatial delay distributions in US airport delays, 2008–2017, including airline subnetworks.
- **Wang, Y., Li, M.Z., Gopalakrishnan, K., Liu, T. (2022). "Timescales of delay propagation in airport networks." *Transportation Research Part E* 161:102687 [meta only; abstract not retrieved].** — [doi:10.1016/j.tre.2022.102687](https://doi.org/10.1016/j.tre.2022.102687)
- **Belkoura, S., Peña, J.M., Zanin, M. (2016). "Generation and recovery of airborne delays in air transport." *Transportation Research Part C* 69:436–450 [tldr].** — [doi:10.1016/j.trc.2016.06.018](https://doi.org/10.1016/j.trc.2016.06.018). Detects delay-generating events by comparing planned and actual trajectories, and uses them to characterise resilience.
- **Baspinar, B. & Koyuncu, E. (2016). "A Data-Driven Air Transportation Delay Propagation Model Using Epidemic Process Models." *International Journal of Aerospace Engineering* 2016:4836260 [abs].** — [doi:10.1155/2016/4836260](https://doi.org/10.1155/2016/4836260). An epidemic-spreading model, motivated by deciding "which elements of the system are 'controlled'."
- **Cai, K., Li, Y., Fang, Y.-P., Zhu, Y. (2022). "A Deep Learning Approach for Flight Delay Prediction Through Time-Evolving Graphs." *IEEE Transactions on Intelligent Transportation Systems* 23(8):11397–11407 [abs].** — [doi:10.1109/tits.2021.3103502](https://doi.org/10.1109/tits.2021.3103502). A graph convolutional network over time-evolving airport graphs for multi-airport delay prediction.

**Robust planning against propagation (design-stage, not information)**
- **Lan, S., Clarke, J.-P., Barnhart, C. (2006). "Planning for Robust Airline Operations: Optimizing Aircraft Routings and Flight Departure Times to Minimize Passenger Disruptions." *Transportation Science* 40(1):15–28 [abs].** — [doi:10.1287/trsc.1050.0134](https://doi.org/10.1287/trsc.1050.0134)
- **Dunbar, M., Froyland, G., Wu, C.-L. (2012). "Robust Airline Schedule Planning: Minimizing Propagated Delay in an Integrated Routing and Crewing Framework." *Transportation Science* 46(2):204–216 [abs].** — [doi:10.1287/trsc.1110.0395](https://doi.org/10.1287/trsc.1110.0395)
- **Yan, C. & Kung, J. (2018). "Robust Aircraft Routing." *Transportation Science* 52(1):118–133 [abs].** — [doi:10.1287/trsc.2015.0657](https://doi.org/10.1287/trsc.2015.0657). A robust optimisation that minimises worst-case total propagated delay over an uncertainty set of *correlated* leg delays, beating stochastic benchmarks on mean, volatility and extremes.

### Inferences
- The literature offers three ready-made "criticality" signals that could weight verification value:
  1. downstream exposure in the rotation and connections (Arıkan et al. 2013; Kafle & Zou 2016's propagated minutes per new minute; Chauhan et al. 2023);
  2. the type of connection, with passenger and crew links strongest (Fleurquin et al. 2013; Chauhan et al. 2023);
  3. the airport's role in the network, which changes daily (Du et al. 2018) and is not always a hub (Zanin et al. 2017).
- Dalmau et al. (2025) hint that ETA error grows with the number of legs flown, i.e. *information error* also propagates down a rotation. This links statement accuracy to propagation, but they leave it as a hypothesis.
- Delay criticality is not the same as information value. A flight on a critical link whose statement is already reliable, or whose delay cannot be acted on, has low verification value. No paper separates the two. This is the core GAP the planned paper can fill.

### Gaps
- I found no paper that asks which flight's *status information* (rather than which flight's *delay*) matters most for network outcomes.
- Some propagation papers were checked only by bibliographic record (Wu 2005; Wong & Tsai 2012; Wang et al. 2022), so their specific findings are not given here.
- Xu, Donohue, Laskey & Chen (2005, ATM Seminar, Bayesian networks) could not be verified; Crossref returned a different paper. Not cited.
- AhmadBeygi, Cohn & Lapp (2010, *IIE Transactions* 42(7):478–489, "Decreasing airline delay propagation by re-allocating scheduled slack") appeared only as a RePEc listing in search, so it is not fully verified.
- I did not retrieve recent (2024–2026) BTS late-aircraft shares.

## 4. Disruption management and airline recovery under uncertain or late information: robust/stochastic recovery, and the value of knowing a delay earlier

### Takeaway
Most recovery models assume the disruption is known and correct:
- Rosenberger et al. 2003
- Bratu & Barnhart 2006
- Marla et al. 2017
- Arıkan, Gürel & Aktürk 2017

A newer line uses probabilistic forecasts of *future* disruptions and shows modest but real value from acting on uncertain information:
- Lee, Marla & Jacquillat (2020): 1–2% lower expected recovery cost.
- Evler et al. (2022): stochastic cost functions beat deterministic ones by up to 15%.
- Liu & Hansen (2016): valuing predictability in GDPs saves up to 13%.
- Badrinath et al. (2020): EOBT error removes up to 50% of metering benefit.
- McCarty & Cohn (2018): preemptive passenger rerouting under uncertain delay length.

None treats a flight-level *statement* as something the planner can pay to verify or ask about before re-planning. That is the opening for the planned paper.

### Cited Findings
**Reviews and foundations**
- **Ball, M., Barnhart, C., Nemhauser, G., Odoni, A. (2007). "Chapter 1: Air Transportation: Irregular Operations and Control." *Handbooks in Operations Research and Management Science* 14, pp. 1–67 [meta].** — [doi:10.1016/S0927-0507(06)14001-3](https://doi.org/10.1016/S0927-0507(06)14001-3)
- **Kohl, N., Larsen, A., Larsen, J., Ross, A., Tiourine, S. (2007). "Airline disruption management—Perspectives, experiences and outlook." *Journal of Air Transport Management* 13(3):149–162 [meta].** — [doi:10.1016/j.jairtraman.2007.01.001](https://doi.org/10.1016/j.jairtraman.2007.01.001)
- **Clausen, J., Larsen, A., Larsen, J., Rezanova, N.J. (2010). "Disruption management in the airline industry—Concepts, models and methods." *Computers & Operations Research* 37(5):809–821 [meta].** — [doi:10.1016/j.cor.2009.03.027](https://doi.org/10.1016/j.cor.2009.03.027)
- **Hassan, L.K., Santos, B.F., Vink, J. (2021). "Airline disruption management: A literature review and practical challenges." *Computers & Operations Research* 127:105137 [abs].** — [doi:10.1016/j.cor.2020.105137](https://doi.org/10.1016/j.cor.2020.105137). Reviews work from 2009–2018; more than 50% of papers postdate Clausen et al. (2010). Discusses the gap between Airline Operations Control Centre (AOCC) practice and research.

**Deterministic recovery building blocks (information assumed correct)**
- **Rosenberger, J.M., Johnson, E.L., Nemhauser, G.L. (2003). "Rerouting Aircraft for Airline Recovery." *Transportation Science* 37(4):408–421 [abs].** — [doi:10.1287/trsc.37.4.408.23271](https://doi.org/10.1287/trsc.37.4.408.23271)
- **Bratu, S. & Barnhart, C. (2006). "Flight operations recovery: New approaches considering passenger recovery." *Journal of Scheduling* 9(3):279–298 [meta].** — [doi:10.1007/s10951-006-6781-0](https://doi.org/10.1007/s10951-006-6781-0)
- **Marla, L., Vaaben, B., Barnhart, C. (2017). "Integrated Disruption Management and Flight Planning to Trade Off Delays and Fuel Burn." *Transportation Science* 51(1):88–111 [abs].** — [doi:10.1287/trsc.2015.0609](https://doi.org/10.1287/trsc.2015.0609). Adds speed changes and flight holds to aircraft and passenger recovery, using European airline data.
- **Arıkan, U., Gürel, S., Aktürk, M.S. (2017). "Flight Network-Based Approach for Integrated Airline Recovery with Cruise Speed Control." *Transportation Science* 51(4):1259–1287 [abs].** — [doi:10.1287/trsc.2016.0716](https://doi.org/10.1287/trsc.2016.0716)
- **Bertsimas, D., Lulli, G., Odoni, A. (2011). "An Integer Optimization Approach to Large-Scale Air Traffic Flow Management." *Operations Research* 59(1):211–227 [abs].** — [doi:10.1287/opre.1100.0899](https://doi.org/10.1287/opre.1100.0899). A flight-by-flight deterministic ATFM integer program with ground-holding, rerouting, speed control and airborne holding. A natural "re-planner" for the planned paper.
- **Hoffman, R. & Ball, M.O. (2000). "A Comparison of Formulations for the Single-Airport Ground-Holding Problem with Banking Constraints." *Operations Research* 48(4):578–590 [abs].** — [doi:10.1287/opre.48.4.578.12417](https://doi.org/10.1287/opre.48.4.578.12417). Banking constraints keep hub banks within time windows to stop delay propagating through the airline's operation.
- **Estes, A.S. & Ball, M.O. (2020). "Equity and Strength in Stochastic Integer Programming Models for the Dynamic Single Airport Ground-Holding Problem." *Transportation Science* 54(4):944–955 [abs].** — [doi:10.1287/trsc.2020.0975](https://doi.org/10.1287/trsc.2020.0975)

**Recovery under uncertain or forecast information; value of earlier information**
- **Lee, J., Marla, L., Jacquillat, A. (2020). "Dynamic Disruption Management in Airline Networks Under Airport Operating Uncertainty." *Transportation Science* 54(4):973–997 [abs].** — [doi:10.1287/trsc.2020.0983](https://doi.org/10.1287/trsc.2020.0983) (SSRN 2017)
  - Model (SRPDM): a stochastic queueing model of hub congestion, a Boeing/Jeppesen flight-planning tool and a recovery IP, solved by look-ahead and sample average approximation.
  - Finding: "leveraging even partial and probabilistic estimates of future disruptions can reduce expected recovery costs by 1%–2%" against a myopic baseline, mainly through deliberate departure holds.
  - Status: **PARTIAL**. This is the value of probabilistic foresight, but information arrives exogenously and is not verified.
- **McCarty, L.A. & Cohn, A.E.M. (2018; online 2017). "Preemptive rerouting of airline passengers under uncertain delays." *Computers & Operations Research* 90:1–11 [tldr + summary].** — [doi:10.1016/j.cor.2017.09.001](https://doi.org/10.1016/j.cor.2017.09.001)
  - Model: when a delay is known but its length is uncertain (known probabilities), passengers are rebooked preemptively. A two-stage stochastic program solved with Benders decomposition; extends to concurrent delays.
- **Evler, J., Schultz, M., Fricke, H., Cook, A. (2022). "Stochastic Delay Cost Functions to Estimate Delay Propagation Under Uncertainty." *IEEE Access* 10:21424–21442 [abs].** — [doi:10.1109/access.2022.3152570](https://doi.org/10.1109/access.2022.3152570)
  - Model: flight-specific delay cost functions over the downstream rotation constraints, made stochastic with conditional probabilities learned from history.
  - Finding: deterministic functions "systematically overestimate" disruption and recovery costs in high-delay situations. Stochastic costs beat deterministic ones by up to 15%, change slot allocations and reduce missed connections.
  - Status: **PARTIAL**. It values propagation under uncertainty per flight, which is a useful ingredient for per-flight verification value.
- **Evler, J., Lindner, M., Fricke, H., Schultz, M. (2022; online 2021). "Integration of turnaround and aircraft recovery to mitigate delay propagation in airline networks." *Computers & Operations Research* 138:105602 [abs].** — [doi:10.1016/j.cor.2021.105602](https://doi.org/10.1016/j.cor.2021.105602)
  - Model: a heterogeneous VRP with time windows plus a resource-constrained project schedule for hub turnarounds, so delay propagation can be estimated in advance. Gives flight-specific delay cost functions that depend on time of day and on the number of succeeding flights.
- **Liu & Hansen (2016)** (Q2): up to 13% saving from valuing predictability; revisions cost more than up-front delay.
- **Taylor et al. (2021)** (Q2): adaptive, early strategic cancellation under forecast uncertainty.
- **Mukherjee & Hansen (2007)** and **Ball, Hoffman & Mukherjee (2010)** (Q2): dynamic GDP revision and distance-based hedging.
- **Badrinath et al. (2020)** (Q1): the value of better airline EOBTs for surface control, with up to 50% of benefit lost at current error levels.
- **Ball et al. (2000)** (Q2): earlier cancellation notice plus compression saved 12.7% of planned delay. Better CDM information let United cut anticipatory cancellations by 25% (about $1.5M).

### Inferences
- **What is already done:**
  1. Error levels of FAA/EUROCONTROL predictions and airline TOBTs/EOBTs are measured (Q1).
  2. Aggregate value of CDM information sharing and of earlier cancellation notice is measured (Ball et al. 2000; EUROCONTROL 2016).
  3. Reporting incentives under slot-allocation mechanisms are theorised (Schummer & Vohra 2013; Schummer & Abizada 2017).
  4. The value of more accurate statements in a *single-airport* optimiser is measured (Badrinath et al. 2020; Mori 2024).
  5. Propagation is modelled and network or flight criticality ranked (Arıkan et al. 2013; Chauhan et al. 2023; Kafle & Zou 2016).
  6. Stochastic recovery with probabilistic foresight shows 1–15% gains (Lee et al. 2020; Evler et al. 2022; Liu & Hansen 2016).
- **The gap the planned paper can fill:**
  - (a) Treat each flight-level statement (ETA, TOBT/EOBT, delay notice, declared cancellation or substitution) as a noisy, possibly biased signal, with error priors drawn from Q1 and strategic bias documented in EUROCONTROL 2016.
  - (b) Give the planner a *costly* action to verify it or ask about it, such as a ready check, a direct query to the AOC, or an ADS-B/turnaround sensing check.
  - (c) Choose *which* statements to verify by their expected value of information inside a re-planning optimiser (GDP slot assignment, holds, swaps, recovery), with the value shaped by downstream propagation exposure.
  - No verified paper combines (a), (b) and (c). Badrinath et al. (2020) and Mori (2024) cover (a) plus value at one airport. Lee et al. (2020) and Evler et al. (2022) cover propagation-aware stochastic recovery. EUROCONTROL's Aircraft Ready Check is a blanket, non-selective form of (b).
- Closest prior work for the related-work section, ranked:
  1. Badrinath et al. 2020
  2. Mori 2024
  3. EUROCONTROL A-CDM Impact Assessment 2016 (§5.3)
  4. Ball et al. 2000
  5. Dalmau et al. 2025
  6. Lee, Marla & Jacquillat 2020
  7. Evler et al. 2022 (IEEE Access)
  8. Arıkan, Deshpande & Sohoni 2013
  9. Chauhan et al. 2023
  10. Schummer & Abizada 2017
  11. Liu & Hansen 2016
  12. Gilbo & Smith 2008

### Gaps
- I found no aviation paper with an explicit *expected value of (perfect or sample) information* analysis for flight-level statements, nor one that models selective verification or auditing of airline-reported data. Searches for both returned nothing verifiable. This absence is a finding, but a final targeted check is advisable before claiming novelty, e.g. NEXTOR/MITRE grey literature on "flight data quality", and FF-ICE / flight-object data-quality studies.
- Recovery papers that treat delay *length* as uncertain (McCarty & Cohn 2018) do not let the planner reduce that uncertainty by acting.
- The value of earlier knowledge is measured in GDP cost terms (Liu & Hansen 2016) and in CDM aggregates (Ball et al. 2000), but not per flight within airline recovery.
- I did not verify any work on the value of information in airport-capacity forecasting (e.g. capacity scenario-tree value of information), so none is cited here.
