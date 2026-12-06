# Capacity information in air traffic flow management: accuracy of announced/forecast airport capacity, GDPs under uncertain capacity, and the value of information

Scope note for the report writer. Every entry below was checked on a real page (publisher, RePEc/IDEAS, Berkeley ITS, MIT DSpace record, arXiv, author PDF, or the full text where noted). Items I could check only through a secondary listing are labeled as such. MIT DSpace returned HTTP 429 (rate limit) for full-text PDFs during this session, so some MIT theses were checked at record/abstract level only. All notes are in English, and titles and names are given exactly.

Shorthand: AAR/ADR = airport arrival/departure rate. "Called rate" = the facility-reported AAR/ADR in FAA ASPM. PAAR = planned AAR (the GDP program rate). GDP = ground delay program. SAGHP/MAGHP = single-/multi-airport ground holding problem. VSS = value of the stochastic solution. EVPI = expected value of perfect information.

---

## Q1. How accurate are announced AARs/ADRs and airport capacity forecasts compared with realized throughput?

### Takeaway
No peer-reviewed, multi-airport study measuring the bias of called AAR/ADR against realized throughput turned up. The evidence is scattered, and it points in both directions. Some sources say planned rates are deliberately set high to "keep pressure" on the runway. Others show human-set rates are overly conservative in weather GDPs, and ASPM's own adjusted-capacity rule falls back to actual counts whenever actuals exceed the called rate. Researchers who need capacity for optimization (Simaiakis & Balakrishnan, Ramanujam & Balakrishnan, Jacquillat & Odoni) estimate it from observed throughput under saturation rather than trusting the called rate. The anchor claim (Jacquillat 2012: ASPM capacity overestimates sustainable throughput) could **not** be verified from the full text in this session.

### Cited Findings
**Anchor thesis (metadata verified, key claim NOT verified)**
- Alexandre Jacquillat, *A queuing model of airport congestion and policy implications at JFK and EWR*. S.M. thesis in Technology and Policy, MIT Engineering Systems Division, 2012; advisor Amedeo R. Odoni. — [DSpace@MIT record, hdl 1721.1/72652](https://dspace.mit.edu/handle/1721.1/72652)
  - What it does (from the abstract): a stochastic, dynamic queuing model of JFK and EWR. The DELAYS numerical model plus a Monte Carlo simulation combine time-varying demand and capacity models, calibrated and validated against historical operations records. It estimates average throughput rates at JFK and EWR under different weather conditions. It attributes the large 2007→2010 delay reduction mainly to a relatively small fall in demand. — [DSpace@MIT record](https://dspace.mit.edu/handle/1721.1/72652)
  - **Not verified here:** the specific finding that ASPM-reported capacity overestimates sustainable throughput. The abstract on the record page does not mention ASPM. The full-text PDF ([bitstream](https://dspace.mit.edu/bitstream/handle/1721.1/72652/808441276-MIT.pdf?sequence=2)) returned HTTP 429 twice, and core.ac.uk returned 403. The report writer should either quote the thesis chapter directly after a manual check or present this as "reported by the owner's reading of the thesis."

**How FAA/ASPM itself treats called rates versus actual counts**
- ASPM's Airport Adjusted Capacity (AAC) rules: if both actual arrivals and actual departures are at or below the called rates, ASPM uses the called rates as "adjusted" capacity. If actuals exceed the called rates, ASPM replaces them with the actual counts, and there are mixed-case rules when only one exceeds. So the FAA's own capacity metric presumes that called rates are sometimes *below* realized throughput, and it corrects them upward from observed counts. — [FAA ASPM help: ASPM Efficiency: AAC Distribution Report](https://aspmhelp.faa.gov/index/ASPM_Efficiency__AAC_Distribution_Report.html)
- FAA Airport Capacity Profiles (2014, prepared for FAA): capacity is reported as a *range* between the ATC Facility Reported Rate (the called rate) and a model-estimated rate. JFK's profile uses ASPM hourly operations, weather and configuration data for FY2009–2010. This was verified from search-result text of the FAA PDFs only, because faa.gov returned 403 to direct fetches. — [FAA Airport Capacity Profiles 2014](https://www.faa.gov/sites/faa.gov/files/airports/planning_capacity/profiles/Airport-Capacity-Profiles-2014.pdf); [JFK Airport Capacity Profile 2014](https://www.faa.gov/sites/faa.gov/files/airports/planning_capacity/profiles/JFK-Airport-Capacity-Profile-2014.pdf)

**Planned AAR (PAAR) versus actual AAR: the only direct comparison found**
- Thomas Vossen (with Michael Ball, Narender Bhogadi, Robert Hoffman), "Demand Uncertainty in Ground Delay Programs," NEXTOR slides, 2004. Full text was read.
  - They compared PAAR with actual AAR by hour at SFO (PAAR from logs, AAR from tower counts) and ATL (command-center logs for both), using samples from March 1998 to November 2000. The questions were whether AAR rose and whether the PAAR–AAR gap narrowed.
  - The slides state that a queue must be maintained "to keep the pressure on the airport" by regulating the PAAR. In other words, planned rates are a control lever chosen to avoid unused slots, not a neutral capacity estimate.
  - They model the PAAR choice as minimizing expected airborne holding subject to a limit on expected or probable unutilized slots, or a weighted sum of the two.
  - Conclusions: demand uncertainty (especially "drift") significantly affects GDP performance; there was "no clear evidence (yet)" that CDM information improvements produced actual uncertainty-reduction benefits; and alternative PAAR-setting policies may help.
  - Source: [NEXTOR slides PDF](https://bpb-us-e1.wpmucdn.com/blog.umd.edu/dist/9/604/files/2019/02/2004_NAS_Vossen-1h5x9xo.pdf). This is grey literature (slides).

**Human-set GDP rates are biased conservative in weather GDPs (SFO stratus)**
- Lara Shisler Cook, Christopher Provan (Mosaic ATM), Christine Riley, Austin Cross (NWS Monterey), "An Operational Evaluation of a Ground Delay Program (GDP) Decision Support Tool Using an Integrated Forecast of Stratus Clearing at San Francisco Airport," AMS 93rd Annual Meeting, paper 10.2, 2013. Full text was read.
  - Stratus cuts the SFO arrival capacity from 60 to 30 per hour. If the GDP rate is too conservative, unnecessary ground delay is taken and arrival capacity is wasted. Controllers avoid the cost and risk of holding and diversions, so historic practice tended toward overly conservative programs.
  - Source: [AMS manuscript PDF](https://studio.m-anage.com/ams/93Annual/webprogram/Manuscript/Paper217892/AMS_GPSM_Paper.pdf)

**Capacity estimated from data instead of called rates**
- Simaiakis & Balakrishnan, "A Queuing Model of the Airport Departure Process," *Transportation Science* 50(1):94–109, 2016, DOI 10.1287/trsc.2015.0603. The full author manuscript was read.
  - Data: ASPM, Newark (EWR). Trained on 2011 and tested on 2007 and 2010.
  - Departure capacity is estimated from "saturation plots" of throughput against the number of aircraft taxiing out. In the 22L|22R VMC configuration, throughput stabilizes at about 10 departures per 15 minutes once about 17 aircraft are taxiing out, and regression trees put EWR in saturation for 16 ≤ N ≤ 31.
  - Average capacity stayed about 10 per 15 minutes in 2007, 2010 and 2011, but the throughput-versus-demand curve shifted, possibly because of route availability, procedures and TMIs.
  - Sources: [author PDF](https://www.mit.edu/~hamsa/pubs/SimaiakisBalakrishnan_TS2014.pdf); [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v50y2016i1p94-109.html)
- Ramanujam & Balakrishnan, "Estimation of Arrival-Departure Capacity Tradeoffs in Multi-Airport Systems," IEEE CDC 2009, pp. 2534–2540. Quantile regression on observed operations estimates convex capacity envelopes for EWR, JFK and LGA and the joint NY system. It identifies runway-configuration geometry and weather as drivers. — [author PDF](https://www.mit.edu/~hamsa/pubs/RamanujamBalakrishnanCDC2009.pdf); [MIT AeroAstro listing](https://aeroastro.mit.edu/publications/balakrishnan-h-ramanujam-varun-estimation-of-arrival-departure-capacity-tradeoffs-in-multi-airport-systems-ieee-conference-on-decision-and-control-cdc-2009-2534-2540-print/)
- Varun Ramanujam, *Estimation and tactical allocation of airport capacity in the presence of uncertainty*, MIT PhD thesis, 2012. It extends the envelope estimation and adds departure capacity to arrivals-only stochastic ground-holding models. — [DSpace@MIT entity](https://dspace.mit.edu/entities/publication/ca678c13-45e5-4534-a002-14f31fb06017)
- Eugene P. Gilbo, "Airport capacity: representation, estimation, optimization," *IEEE Transactions on Control Systems Technology* 1(3), 1993. It introduced the arrival–departure capacity curve (envelope) and the allocation of capacity between arrivals and departures. Later papers describe the envelope as enclosing observed arrival/departure counts. One later paper notes that Gilbo's 1993 illustration used a made-up data set for a fictitious airport; I saw this only in search-result text. Verified via a catalog record; pages and DOI were not verified. — [catalog record](https://manuscript.isc.ac/Inventory/49/995974.htm)
- Gilbo, "Optimizing Airport Capacity Utilization in Air Traffic Flow Management Subject to Constraints at Arrival and Departure Fixes," *IEEE TCST* 5(5), 1997, DOI 10.1109/87.623035. — [ROSA P full text](https://rosap.ntl.bts.gov/view/dot/8937/dot_8937_DS1.pdf)
- Review: Seungjun Lee, Juhwan Lee, Hojong Baik, "공항 수용량 산정 동향 (An Overview of Current Research and Developments in Airport Capacity Estimation)," *J. Korean Soc. Aviation and Aeronautics* 32(4):60–72, 2024, DOI 10.12985/ksaa.2024.32.4.60.
  - Summarizing ACRP Report 104 (TRB 2014), it says historical-throughput methods tend to *underestimate* true capacity because low-demand periods hide unused capacity.
  - It also lists data-driven AAR predictors: Jones et al. 2017, gradient boosting; Choi & Kim 2021, MLP/RNN/LSTM on ATL 2013–2017 validated on 2018; Tien et al. 2015, ASPM-based capacity predictions for 35 U.S. airports validated with bias and MAE.
  - Source: [JKSAA article page](https://www.jksaa.org/archive/view_article?pid=jksaa-32-4-60)

**Forecast accuracy for AAR inputs**
- R.A. DeLaura, R.F. Ferris, F.M. Robasky, S.W. Troxel, N.K. Underhill, *Initial Assessment of Wind Forecasts for Airport Acceptance Rate (AAR) and Ground Delay Program (GDP) Planning*, MIT Lincoln Laboratory Project Report ATC-414, 29 Jan 2014, for the FAA. Full text was read.
  - Traffic managers have no widely available decision support for setting a *sustainable* AAR.
  - TAF surface-wind forecasts were compared with METAR at EWR over 639 days (2011–2013), and HRRR/RAP/RUC model forecasts on 21 days, 16 of them with TMIs, at 2–8 hour horizons.
  - The probability of choosing the optimal runway from TAF or MODEL forecasts was only 0.55–0.60 at every horizon. For winds-aloft impacts, the probability of predicting an operational impact was 0.85–0.95 and the false-impact probability 0.1–0.3, rising with horizon.
  - Source: [LL report PDF](https://www.ll.mit.edu/sites/default/files/publication/doc/2018-05/DeLaura_2014_ATC-414.pdf)
- Kicinger, Chen, Steiner, Pinto, "Airport capacity prediction with explicit consideration of weather forecast uncertainty," *Journal of Air Transportation*, 2016. The model maps deterministic, error-modeled or ensemble weather forecasts to probability distributions of arrival and departure capacity per runway configuration. Validation at ATL found that how forecast uncertainty is represented has only a limited effect on prediction accuracy. Verified at record and abstract level; volume and pages were not verified. — [UCAR OpenSky record](https://data.ucar.edu/dataset/ead92877-8020-493c-b963-5b65e999a6d1); [UCAR impacts page](https://impacts.ucar.edu/en/publications/airport-capacity-prediction-with-explicit-consideration-of-weathe/)
- Avery & Balakrishnan, "Data-Driven Modeling and Prediction of the Process for Selecting Runway Configurations," *Transportation Research Record* 2600:1–11, 2016, DOI 10.3141/2600-01. A discrete-choice model of runway-configuration selection uses LGA and EWR data from 2011–2012. A related conference paper reports about 80% (LGA) and 82% (SFO) accuracy three hours ahead; that figure comes from a search snippet of the conference version and was not checked in the TRR text. — [author PDF](https://www.mit.edu/~hamsa/pubs/AveryBalakrishnan_TRR2016.pdf); [MIT AeroAstro listing](https://aeroastro.mit.edu/publications/j-avery-and-h-balakrishnan-data-driven-modeling-and-prediction-of-the-runway-configuration-selection-process-transportation-research-record-journal-of-the-transportation-researc/)
- Jacquillat & Odoni, "A roadmap toward airport demand and capacity management," *Transportation Research Part A* 114(PA):168–185, 2018, DOI 10.1016/j.tra.2017.09.027. The abstract finds that airport throughput varies substantially and that capacity depends on infrastructure and operating procedures. — [IDEAS](https://ideas.repec.org/a/eee/transa/v114y2018ipap168-185.html)

### Inferences
- The announced number is not a pure measurement. The PAAR is a control choice (Vossen et al. 2004). Called rates are human judgments that ASPM itself overrides with actual counts when exceeded. Weather-GDP rates are pushed conservative by risk aversion (Cook et al. 2013). So any "verification" model should allow announced capacity = true capacity + bias that depends on context (weather, configuration, who sets it), and not only zero-mean noise.
- The direction of bias may depend on regime. In good weather, called rates may sit above sustainable throughput (the Jacquillat 2012 anchor, if confirmed) or below actual counts (the ASPM AAC rule). In weather GDPs, rates are set conservatively low. This makes "which number to check" depend on the state, which suits a VOI-by-input analysis.
- Throughput-based capacity estimation has a known censoring problem: low demand hides capacity (ACRP 104 via Lee et al. 2024; saturation-plot logic in Simaiakis & Balakrishnan). Verifying a called rate against observed throughput is only informative in saturated periods.

### Gaps
- Full-text confirmation of the Jacquillat 2012 ASPM-overestimation finding, including its numbers, was blocked by the DSpace rate limit. Recheck manually.
- No peer-reviewed, multi-airport, multi-year study of the bias or error of called AAR/ADR against realized throughput (for example, a distribution of called minus realized by airport, weather and configuration) was found. Vossen et al. (2004) is slides only, with two airports and data from 1998–2000.
- The FAA Airport Capacity Profiles' numerical comparisons of called versus model-estimated rates could not be read (faa.gov returned 403).
- A search result suggested an FAA document says facility benchmark rates depend strongly on how aggressively management sets targets. I could not identify or verify that source, so it is excluded.

---

## Q2. Ground delay programs under capacity uncertainty: static and dynamic stochastic models. What do they say about the value of better capacity information?

### Takeaway
The classic line runs from Richetta & Odoni (static 1993, dynamic 1994), through Ball–Hoffman–Odoni–Rifkin (2003), Mukherjee & Hansen (2007), Liu–Hansen–Mukherjee (2008, scenario trees from empirical capacity data) and Ball–Hoffman–Mukherjee (2010, RBD), to Estes & Ball (2020) and recent distributionally robust versions (Wu, Estes, Li). These papers treat the capacity distribution or scenario tree as given and value *modeling* uncertainty (VSS-type) or *adapting* to forecast updates (dynamic versus static). None prices verifying a specific stated input before optimizing.

### Cited Findings
- Richetta & Odoni, "Solving Optimally the Static Ground-Holding Policy Problem in Air Traffic Control," *Transportation Science* 27(3):228–238, 1993, DOI 10.1287/trsc.27.3.228. A stochastic LP for single-airport static ground holding under probabilistic capacity scenarios, solvable on a PC. It is compared with a deterministic solution and with a passive no-ground-hold strategy across weather scenarios. — [INFORMS](https://pubsonline.informs.org/doi/fpi/10.1287/trsc.27.3.228); [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v27y1993i3p228-238.html)
- Richetta & Odoni, "Dynamic solution to the ground-holding problem in air traffic control," *Transportation Research Part A* 28(3):167–185, 1994. The dynamic extension, in which decisions are revised as information arrives. — [IDEAS](https://ideas.repec.org/a/eee/transa/v28y1994i3p167-185.html)
- Richetta, *Operations Research* 43(5):758–770, 1995. Tests static and dynamic optimal solutions and a fast heuristic on Boston Logan data (verified at listing level). — [EconPapers](https://econpapers.repec.org/RePEc:inm:oropre:v:43:y:1995:i:5:p:758-770)
- Ball, Hoffman, Odoni, Rifkin, "A Stochastic Integer Program with Dual Network Structure and Its Application to the Ground-Holding Problem," *Operations Research* 51(1):167–171, 2003, DOI 10.1287/opre.51.1.167.12795. A static stochastic model with aggregate arrival-slot decisions. The constraint matrix is a dual network, so the LP relaxation is integral, and the model fits CDM GDP procedures. — [IDEAS](https://ideas.repec.org/a/inm/oropre/v51y2003i1p167-171.html); [NEXTOR 1999 report version, UMD DRUM](https://drum.lib.umd.edu/items/6246815d-3b2f-4a51-9c51-e7513e15681e/full)
- Mukherjee & Hansen, "A Dynamic Stochastic Model for the Single Airport Ground Holding Problem," *Transportation Science* 41(4):444–456, 2007, DOI 10.1287/trsc.1070.0210.
  - A multistage stochastic IP that revises ground delays as weather forecasts update (scenario tree).
  - Gains over static models are largest under strict ground-holding policy, when early GDP cancellation is likely, and at airports with a low ratio of adverse to good-weather capacity.
  - Search-result text describes a conference version (hypothetical DFW) in which the dynamic model saves 10–30% of delay cost compared with the static model. This is unconfirmed; see Gaps.
  - Sources: [Berkeley ITS](https://its.berkeley.edu/publications/dynamic-stochastic-model-single-airport-ground-holding-problem); [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v41y2007i4p444-456.html)
- Liu, Hansen, Mukherjee, "Scenario-based air traffic flow management: From theory to practice," *Transportation Research Part B* 42(7–8):685–702, 2008, DOI 10.1016/j.trb.2008.01.002.
  - Builds scenario trees from *empirical* airport capacity data.
  - Finds that applying static or dynamic scenario-based optimization at real airports costs considerably more than theory predicts, because actual capacities vary around the nominal scenario values and scenario trees are hard to navigate under uncertainty.
  - Explores ways to tune scenarios and trees.
  - Sources: [Berkeley ITS](https://its.berkeley.edu/publications/scenario-based-air-traffic-flow-management-theory-practice); [IDEAS](https://ideas.repec.org/a/eee/transb/v42y2008i7-8p685-702.html)
- Pei-Chen Barry Liu & Mark Hansen, "Scenario-Free Sequential Decision Model for the Single Airport Ground Holding Problem," 11th World Conference on Transport Research, 2007. A sequential decision model not restricted to a small scenario set; computational feasibility shown. — [Berkeley ITS](https://its.berkeley.edu/publications/scenario-free-sequential-decision-model-single-airport-ground-holding-problem)
- Inniss & Ball, "Estimating One-Parameter Airport Arrival Capacity Distributions for Air Traffic Flow Management," *Air Traffic Control Quarterly* 12(3):223–251, 2004. Seasonal capacity distributions for SFO, from historical data via set-partitioning clustering, used as input to a static stochastic ground-holding model. — [TRID](https://trid.trb.org/View/743720); [UMD dissertation record](https://drum.lib.umd.edu/handle/1903/6256)
- Ball, Hoffman, Mukherjee, "Ground Delay Program Planning Under Uncertainty Based on the Ration-by-Distance Principle," *Transportation Science* 44(1):1–14, 2010, DOI 10.1287/trsc.1090.0289. Ration-by-distance minimizes total expected delay under stated assumptions about dynamic GDP control under capacity uncertainty. — [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v44y2010i1p1-14.html)
- Mukherjee, Hansen, Grabbe, "Ground delay program planning under uncertainty in airport capacity," *Transportation Planning and Technology* 35(6):611–628, 2012. An algorithm assigns departure delays under probabilistic capacity and revises them as weather forecasts update. Case study: SFO with uncertain fog-clearance time. — [IDEAS](https://ideas.repec.org/a/taf/transp/v35y2012i6p611-628.html)
- Ramanujam & Balakrishnan, "Increasing Efficiency though Flexibility in Airport Resource Allocation" (sic, "though"), IEEE CDC 2014 per the author-site filename. Full text was read.
  - Shows a trade-off: the more the first-stage allocation adapts to capacity-forecast updates (dynamic model), the less slot-swap flexibility airlines have in the CDM stage.
  - Proposes a hybrid static–dynamic model, tested on the LGA GDP of 17 Feb 2006 (542 arrivals, 27 airlines).
  - The dynamic model does better with longer planning horizons because more capacity information can be acquired and used. The static model takes over as the expected duration of reduced capacity grows. The hybrid is rarely worst.
  - Source: [author PDF](https://www.mit.edu/~hamsa/pubs/RamanujamBalakrishnanCDC2014.pdf)
- Estes & Ball, "Equity and Strength in Stochastic Integer Programming Models for the Dynamic Single Airport Ground-Holding Problem," *Transportation Science* 54(4):944–955, 2020, DOI 10.1287/trsc.2020.0975. Explains, via stochastic network-flow polyhedra, why the Mukherjee–Hansen formulation is strong. Proposes a smaller model that is just as strong and defines an equity property. — [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v54y2020i4p944-955.html)
- Wu, Estes, Li, "Distributionally Robust Airport Ground Holding Problem under Wasserstein Ambiguity Sets," arXiv:2306.09836 (v1 Jun 2023; v3 Nov 2026; no journal listed).
  - Capacity distributions come from Gaussian-process regression on Denver (DEN) 2021–2023 weather and operations, with the Wasserstein radius calibrated chronologically.
  - Against stochastic SAGHP, mean cost falls about 2.6% and CVaR90 about 8%, without the excess conservatism of classical robust optimization.
  - Source: [arXiv](https://arxiv.org/abs/2306.09836)
- Wu, Zhu, Li, Zhou, Li, Li, "Distributionally Robust Ground Delay Programs with Learning-Driven Airport Capacity Predictions," arXiv:2402.11415 (2024). A deep-learning forecast of capacity distributions across an airport network feeds a DR multi-airport GDP, which outperforms stochastic optimization under distribution shift. — [arXiv](https://arxiv.org/abs/2402.11415)
- Wu, Zhu, Li, Li, "Integrated Prediction and Distributionally Robust Optimization for Air Traffic Management," arXiv:2509.18492 (Sep 2025). Reports up to 15.6% improvement of DR-MAGHP over SP-MAGHP under capacity distribution shifts. — [arXiv](https://arxiv.org/abs/2509.18492)
- Starita, Strauss, Fei, Jovanović, Ivanov, Pavlović, Fichert, "Air Traffic Control Capacity Planning Under Demand and Capacity Provision Uncertainty," *Transportation Science* 54(4):882–896, 2020. A European en-route setting in which capacity means controller staffing. Uses a decomposition over many traffic scenarios with uncertain capacity provision, and real data. — [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v54y2020i4p882-896.html)
  - Follow-up: Künnen, Strauss, Ivanov, Jovanović, Fichert, Starita, "Cross-Border Capacity Planning in Air Traffic Management Under Uncertainty," *Transportation Science* 57(4):999–1018, 2023. Cross-border sharing saves up to 8.4%. — [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v57y2023i4p999-1018.html)

### Inferences
- The GDP literature already measures three kinds of "information value": (i) modeling uncertainty versus a deterministic forecast (VSS-type; Richetta & Odoni 1993; Ball et al. 2003); (ii) adapting to forecast updates (dynamic versus static, reported as 10–30% in a Mukherjee & Hansen DFW example but unconfirmed; horizon-dependent in Ramanujam & Balakrishnan 2014); and (iii) robustness to a misspecified capacity distribution (DRO, 2.6–15.6%).
- Liu, Hansen & Mukherjee (2008) is the closest classic result to "stated numbers may be wrong." Optimizers built on nominal scenario capacities lose much of their theoretical benefit when realized capacity departs from those nominal values. This is the regret of trusting stated inputs, but it is reported in aggregate, not per input, and without a verification option.

### Gaps
- No GDP paper found that gives the planner a costly *pre-optimization verification* action (for example, confirming the AAR for specific hours, or the clearance time) and computes the value per input (EVSI/EVPI by input).
- The 10–30% dynamic-versus-static figure (hypothetical DFW) comes only from search-result text describing a Mukherjee–Hansen conference version. It was not checked in any full text and should be treated as unconfirmed.

---

## Q3. Value of information and value of forecast accuracy in ATFM

### Takeaway
There are a few quantified results. Capacity scenarios built from weather forecasts (TAF/STRATUS) cut GDP delay cost by 5–30% compared with scenarios that ignore the forecast (Buxi). Valuing predictability saves up to 13% (Liu & Hansen 2016). A forecast-error-aware tool (GPSM) cut SFO delay by about 20–25%, and its benefit curve is explicitly traced against forecast accuracy (Cook et al. 2013). But better *forecast accuracy alone* did not improve GDP outcomes until the decision procedure changed (Clark 2009; Cook et al. 2013). No explicit EVPI or EVSI computation per stated input was found.

### Cited Findings
- Buxi & Hansen, "Generating day-of-operation probabilistic capacity scenarios from weather forecasts," *Transportation Research Part C* 33:153–166, 2013, DOI 10.1016/j.trc.2012.12.006.
  - Builds capacity scenarios from TAF and from the SFO STRATUS forecast, using past issued forecasts paired with *realized* capacity, for a static stochastic GDP model.
  - TAF-based scenarios give delay costs similar to STRATUS-based ones.
  - Buxi's Berkeley dissertation reports that forecast-based scenarios reduce delay cost by 5–30% compared with scenarios that do not use the forecast, and that a TAF-based DTW method gives the lowest cost among the scenario methods.
  - Sources: [Berkeley ITS](https://its.berkeley.edu/publications/generating-day-operation-probabilistic-capacity-scenarios-weather-forecasts); [dissertation, eScholarship](https://escholarship.org/uc/item/9gz9c989)
- Yi Liu & Mark Hansen, "Incorporating Predictability Into Cost Optimization for Ground Delay Programs," *Transportation Science* 50(1):132–149, 2016.
  - Adds premiums for unplanned delay and for planned-but-unincurred delay. Builds a static no-revision model and a dynamic one-revision model (deterministic queueing with continuous approximation), and chooses the planned capacity-recovery time (that is, the GDP end or cancellation time) to minimize expected cost.
  - SFO case: up to 13% cost savings, depending on the premiums.
  - Sources: [Berkeley ITS](https://its.berkeley.edu/publications/incorporating-predictability-cost-optimization-ground-delay-programs); [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v50y2016i1p132-149.html); [INFORMS news release](https://www.informs.org/News-Room/INFORMS-Releases/News-Releases/INFORMS-journal-study-Learning-early-about-late-flights)
- Cook, Provan, Riley, Cross, AMS 2013 (GPSM operational evaluation at SFO, 2012). Full text was read.
  - The SFO Marine Stratus Forecast System, deployed in 2004, improved the accuracy of forecast clearing times, yet produced no measurable improvement in GDP planning or efficiency. The probabilistic product was hard for traffic managers to interpret.
  - GPSM uses the historical forecast-error distribution to pick GDP parameters. When GPSM recommendations were followed, there were over 1,600 fewer minutes of initial delay per GDP (a 20% reduction), and planned use of arrival slots after clearing improved 29% over 2009–2011 (62% when adjusted for forecast errors).
  - Fig. 6 plots the delay reduction against the percent change in forecast accuracy over 2011 SFO stratus GDPs: about 25% at current accuracy, rising with better accuracy and falling with worse. A wider forecast-error distribution makes the recommendation more conservative.
  - The paper also cites the claim that about two-thirds ($19B) of weather delays would be avoidable with perfect weather forecasts. This is a secondary citation inside the paper, not its own estimate.
  - Source: [AMS manuscript PDF](https://studio.m-anage.com/ams/93Annual/webprogram/Manuscript/Paper217892/AMS_GPSM_Paper.pdf)
- David A. Clark, "Investigating a new ground delay program strategy for coping with SFO stratus," 89th AMS Annual Meeting (ARAM Special Symposium on Weather–ATM Integration), Jan 2009. Reliable probabilistic stratus forecasts had not translated into better GDP efficiency, because the ways forecasts enter GDP decisions and the GDP strategy itself could not exploit the forecast skill. It frames the trade-off as delay savings against the risk of premature release (holding, diversions, workload). — [MIT LL publication page](https://www.ll.mit.edu/r-d/publications/investigating-new-ground-delay-program-strategy-coping-sfo-stratus)
- Vossen et al. 2004 (NEXTOR slides) explicitly ask "what is the cost of uncertainty and what is the value of reducing that uncertainty?" for *demand* uncertainty (pop-ups, cancellations, drift), framing it as the "value of information-sharing" under CDM. Simulation shows airborne holding and utilization are sensitive to cancellation probability and drift. — [NEXTOR slides PDF](https://bpb-us-e1.wpmucdn.com/blog.umd.edu/dist/9/604/files/2019/02/2004_NAS_Vossen-1h5x9xo.pdf)
- Ke Liu & Mark Hansen, "Excess Delay from GDP: Measurement and Causal Analysis," ICRAT 2022 (arXiv:2405.11211). On 1,210 GDPs at 33 U.S. airports in 2019, mean excess delay is 35.4 minutes (SD 20.6) per restricted flight. Regularized regression (ridge was best) links it to gate-out and taxi-out variability, *program rate setting and revisions*, and GDP duration. — [arXiv](https://arxiv.org/abs/2405.11211)
- Jacquillat, Odoni, Webster (2017, TS; details in Q4): the value of modeling *queue* stochasticity rather than deterministic queues is 5–20% of congestion cost. — [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v51y2017i1p155-176.html)
- Cox & Kochenderfer, "Ground Delay Program Planning Using Markov Decision Processes," *Journal of Aerospace Information Systems* 13:134–142, 2016. An MDP formulation of GDP planning under probabilistic capacity. Verified only through a reference list in a later paper and through Gopalakrishnan & Balakrishnan's description, which also notes the approach's computational complexity. — [Gopalakrishnan & Balakrishnan, CDC 2017 PDF](https://www.mit.edu/~hamsa/pubs/GopalakrishnanBalakrishnanCDC2017.pdf)
- Ke Liu, Fan Hu, Hui Lin, Xi Cheng, Jianan Chen, Jilin Song, Siyuan Feng, Gaofeng Su, Chen Zhu, "Deep Reinforcement Learning for Real-Time Ground Delay Program Revision and Corresponding Flight Delay Assignments," arXiv:2405.08298 (2024). Offline RL (behavioral cloning, CQL) on an EWR 2019 simulator, with AAR uncertainty among its stated sources of uncertainty. The models struggled to learn, which the authors attribute possibly to oversimplified environment assumptions. — [arXiv](https://arxiv.org/abs/2405.08298)

### Inferences
- What is done: (a) forecast-informed scenarios versus none (Buxi & Hansen); (b) a decision-tool benefit curve as a function of forecast accuracy (GPSM Fig. 6), the nearest thing to a "value of forecast accuracy" curve in GDP practice; (c) the value of early knowledge (Liu & Hansen 2016); (d) static versus dynamic value of updates; (e) robustness to distribution shift (DRO).
- The repeated finding that more accurate forecasts did not help until the decision rule used the error distribution (Clark 2009; Cook et al. 2013) supports pricing information by the *optimizer's regret* rather than by forecast-error metrics. The value of a better number depends on whether the optimizer acts on it.
- What is not done: (1) EVPI or EVSI *per stated input* (AAR level by hour, clearance time, runway configuration, ADR, demand pop-ups) computed from one optimizer, to rank which numbers to verify; (2) verification as a costly decision taken *before* optimization; (3) error models fitted to *announced* values (called rate, PAAR) against realized throughput rather than to weather forecasts. Liu & Hansen (2022/2024) identify rate setting as a driver of excess delay only by regression, not by counterfactual regret.

### Gaps
- No paper found that reports EVPI for the GDP problem in so many words. A targeted search for "value of perfect information" with ground holding returned nothing citable.
- A 2017 *Journal of Advanced Transportation* paper (DOI 10.1155/2017/7494213) on GDP file time and cancellation under uncertain capacity, reported in a snippet as cutting total delay 14.7%, could not be opened (403). Its authors and claims are unverified and it is excluded.
- Exact values from GPSM Fig. 6 at ±X% accuracy could not be read from the text extraction; only about 25% at the current accuracy is stated in the text.

---

## Q4. Jacquillat's own work: runway configuration DP, integrated scheduling, later work on information and forecasts, and data used

### Takeaway
Jacquillat's line (with Odoni and Webster) builds a stochastic queuing model of New York airports with *endogenous* capacity utilization: dynamic control of runway configuration and of the arrival/departure service-rate balance. Schedule interventions are layered on top. Capacity enters as data-calibrated, weather-dependent service rates rather than as announced rates. His later GDP work (TS 2022) shows that optimization can rely on *predicted* unobserved inputs (passenger itineraries) and stays robust to imperfect knowledge. None of his papers found here prices verifying a stated input.

### Cited Findings
- Jacquillat 2012 S.M. thesis (JFK, EWR): see Q1. Historical operations records calibrate time-varying demand and capacity; average throughput is estimated by weather condition. — [DSpace@MIT](https://dspace.mit.edu/handle/1721.1/72652)
- Jacquillat & Odoni, "Endogenous control of service rates in stochastic and dynamic queuing models of airport congestion," *Transportation Research Part E* 73:133–151, 2015, DOI 10.1016/j.tre.2014.10.014. Integrates a tactical capacity-utilization model, in which arrival and departure service rates are controlled over the day, with a strategic queuing model. It reproduces the average and variability of delays at New York's airports relatively well. Delays are found to be extremely sensitive to small changes in schedules or capacity. — [IDEAS](https://ideas.repec.org/a/eee/transe/v73y2015icp133-151.html)
- Jacquillat & Odoni, "An Integrated Scheduling and Operations Approach to Airport Congestion Mitigation," *Operations Research* 63(6):1390–1410, 2015, DOI 10.1287/opre.2015.1428. An iterative algorithm combines a stochastic queuing model, a DP model of capacity utilization and an IP model of schedule interventions. The integrated approach beats sequential scheduling-then-operations. The working paper was JFK-focused (ESD-WP-2013-17). — [INFORMS](https://pubsonline.informs.org/doi/fpi/10.1287/opre.2015.1428); [IDEAS](https://ideas.repec.org/a/inm/oropre/v63y2015i6p1390-1410.html); [DSpace record](https://dspace.mit.edu/handle/1721.1/99331)
- Jacquillat, Odoni, Webster, "Dynamic Control of Runway Configurations and of Arrival and Departure Service Rates at JFK Airport Under Stochastic Queue Conditions," *Transportation Science* 51(1):155–176, 2017, DOI 10.1287/trsc.2015.0644.
  - A DP jointly selects the runway configuration and the arrival/departure rate balance as a function of schedules, queue lengths, and weather and wind.
  - An exact DP and a one-step look-ahead approximation are near-optimal.
  - The optimal policy is path-dependent. Modeling queue stochasticity is worth 5–20%, and savings against heuristics that mimic current practice are 20–30%.
  - It uses real-time information on schedules and meteorological conditions. The abstract does not say whether forecasts or the data source enter the model.
  - Sources: [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v51y2017i1p155-176.html); [Penn State Pure](https://pure.psu.edu/en/publications/dynamic-control-of-runway-configurations-and-of-arrival-and-depar/); [ESD working paper record](https://dspace.mit.edu/handle/1721.1/102975)
- Jacquillat & Odoni 2018 TR-A roadmap: see Q1. Throughput variability, the non-linearity of on-time performance, and the demand-management trade-offs. — [IDEAS](https://ideas.repec.org/a/eee/transa/v114y2018ipap168-185.html)
- Jacquillat, "Predictive and Prescriptive Analytics Toward Passenger-Centric Ground Delay Programs," *Transportation Science* 56(2):265–298, 2022, DOI 10.1287/trsc.2021.1081. Passenger itineraries, which traffic managers cannot see, are *predicted* with statistical learning and fed into a GDP optimizer that trades off flight and passenger delays. On real-world data, passenger delays drop substantially for a small increase in flight-delay cost, and the approach is robust to imperfect itinerary knowledge. — [IDEAS/EconPapers](https://econpapers.repec.org/RePEc:inm:ortrsc:v:56:y:2022:i:2:p:265-298); [DSpace open-access record](https://dspace.mit.edu/handle/1721.1/144176)

### Inferences
- In Jacquillat's models, capacity is an *estimated* operational quantity (service rates by configuration and weather) rather than the announced AAR/ADR. This is a modeling choice that already implies "don't trust the called rate."
- TS 2022 is the closest Jacquillat result to the planned paper: an optimizer driven by predicted, unverifiable inputs, with a robustness check. It does not ask which predicted inputs are worth verifying or what verification is worth.
- "Delays are extremely sensitive to small capacity changes" (TR-E 2015) suggests the regret from a wrong capacity number is large and convex, which favors verifying capacity in tight hours.

### Gaps
- Exact data sources (ASPM years, weather inputs) for OR 2015 and TS 2017 were not confirmed. The abstracts do not state them, and DSpace full texts were rate-limited.
- No Jacquillat paper on the value of capacity or forecast information was found in this search. A dedicated search of his recent (2023–2026) publications was not completed.

---

## Q5. Work that treats announced capacity as a claim to check against observed throughput, or estimates capacity from data instead of trusting the announced rate

### Takeaway
Estimating capacity from data is well established: Gilbo envelopes (1993), quantile-regression envelopes (Ramanujam & Balakrishnan 2009), saturation-plot departure capacity (Simaiakis & Balakrishnan 2016), and forecast-to-capacity models (Kicinger et al. 2016; Buxi & Hansen 2013). Operationally, ASPM already "checks" the called rate against actual counts after the fact (the AAC rule). The literature does **not**, as far as found, model an announced rate as a possibly biased claim whose verification has a cost and an optimizer-regret value.

### Cited Findings
- ASPM AAC rule: called rates are overridden by actual counts when actuals exceed them. This is a built-in ex-post check of the announced number. — [FAA ASPM help](https://aspmhelp.faa.gov/index/ASPM_Efficiency__AAC_Distribution_Report.html)
- Gilbo 1993 (IEEE TCST 1(3)): capacity envelopes from historical arrival–departure counts. — [catalog record](https://manuscript.isc.ac/Inventory/49/995974.htm)
- Ramanujam & Balakrishnan 2009 (IEEE CDC): quantile-regression capacity envelopes from observed operations for EWR, JFK, LGA and the NY system. — [author PDF](https://www.mit.edu/~hamsa/pubs/RamanujamBalakrishnanCDC2009.pdf)
- Simaiakis & Balakrishnan 2016 (TS 50(1)): saturation-plot estimates of departure capacity from ASPM. Capacity is defined by the throughput plateau, not by the called ADR. — [author PDF](https://www.mit.edu/~hamsa/pubs/SimaiakisBalakrishnan_TS2014.pdf)
- Vossen et al. 2004: PAAR versus actual AAR at SFO and ATL, 1998–2000, with the explicit research question of whether the gap was narrowing. — [NEXTOR slides](https://bpb-us-e1.wpmucdn.com/blog.umd.edu/dist/9/604/files/2019/02/2004_NAS_Vossen-1h5x9xo.pdf)
- Liu, Hansen, Mukherjee 2008 (TR-B): realized capacity varies around nominal scenario capacities, which erodes optimizer performance. — [Berkeley ITS](https://its.berkeley.edu/publications/scenario-based-air-traffic-flow-management-theory-practice)
- Buxi & Hansen 2013 (TR-C): pairs *issued* forecasts with *realized* capacity to build scenarios, an empirical forecast-to-outcome calibration. — [Berkeley ITS](https://its.berkeley.edu/publications/generating-day-operation-probabilistic-capacity-scenarios-weather-forecasts)
- Cook et al. 2013 (GPSM): uses the archive of *forecast errors* (forecast clearing time against actual) to set GDP parameters, treating the forecast as a noisy claim with a known error distribution. — [AMS PDF](https://studio.m-anage.com/ams/93Annual/webprogram/Manuscript/Paper217892/AMS_GPSM_Paper.pdf)
- DeLaura et al. 2014 (ATC-414): verifies TAF and model wind forecasts against METAR at EWR as inputs to AAR and runway choice; the optimal runway is chosen only 55–60% of the time. — [LL report](https://www.ll.mit.edu/sites/default/files/publication/doc/2018-05/DeLaura_2014_ATC-414.pdf)
- Wu, Estes, Li (arXiv 2306.09836): capacity distributions learned from DEN data, with a calibrated ambiguity radius that hedges against the stated distribution being wrong. — [arXiv](https://arxiv.org/abs/2306.09836)

### Inferences
**Summary for positioning the planned paper (what is done and where the gap is):**

| Element of the planned paper | Closest prior work | Status |
|---|---|---|
| Stated capacity may be wrong | Liu–Hansen–Mukherjee 2008; Jacquillat 2012 (claim unverified here); ASPM AAC rule; Vossen et al. 2004; Cook et al. 2013 | Documented, but no systematic multi-airport bias study of called AAR/ADR versus realized throughput found |
| Estimate the true capacity from data | Gilbo 1993; Ramanujam & Balakrishnan 2009; Simaiakis & Balakrishnan 2016; Kicinger et al. 2016; Buxi & Hansen 2013 | Done (estimation), not framed as checking a claim |
| Optimizer under uncertain capacity | Richetta & Odoni 1993/94; Ball et al. 2003; Mukherjee & Hansen 2007; Ball et al. 2010; Estes & Ball 2020; DRO (Wu et al. 2023–2025); runway configuration DP (Jacquillat et al. 2017) | Done |
| Value of better information, aggregate | Buxi & Hansen (5–30%); Liu & Hansen 2016 (13%); GPSM curve (about 25% at current accuracy); dynamic versus static (10–30%, unconfirmed); queue-stochasticity VSS (5–20%) | Partly done (aggregate, forecast-level) |
| Which specific stated inputs to verify, ranked by optimizer regret / EVSI, with a verification cost, before optimizing | Nothing found | **Gap** |
| Announced value as a strategic or biased claim (who sets it, incentives) | Vossen et al. 2004 (PAAR as a control lever); Cook et al. 2013 (conservative human rates) | Noted qualitatively only; **gap** for a formal model |

- The cleanest empirical hook for the planned paper is ASPM: it carries called AAR/ADR and actual counts by hour, which allows an error model for announced capacity conditional on saturation. Combine that with a standard stochastic GDP (Ball et al. 2003, static; Mukherjee & Hansen 2007, dynamic) to compute per-input EVPI/EVSI.

### Gaps
- No paper found that formulates "verify-then-optimize" for ATFM inputs, or that ranks inputs (AAR by hour, ADR, runway configuration, clearance time, pop-up demand) by their value of verification.
- The direction and size of called-rate bias by regime (VMC versus IMC, configuration) remains undocumented in peer-reviewed form in this search. The anchor Jacquillat 2012 claim needs a manual full-text check.
- European declared-capacity versus realized-throughput studies were not covered. One search hit (Starita et al. 2020) concerns en-route staffing capacity, not declared airport capacity.
