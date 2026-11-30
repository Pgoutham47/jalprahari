# Civic Governance and Citizen-Service Delivery Problems in Indore / Madhya Pradesh (for AI prototype selection)

Research date: 29 Nov 2026. Sources are mostly news (Free Press Journal, Amar Ujala, Dainik Jagran, Patrika), plus NHRC, CAG (via Down To Earth), official IMC and Smart City pages, and Wikipedia for the Bhagirathpura timeline. Many figures come from single news reports and could not be checked against official dashboards; this is flagged inline.

## 1. Grievance redressal: CM Helpline 181, IMC 311, Jan Sunwai (volume, backlog, closure quality, repeat complaints)

### Takeaway
CM Helpline 181 runs at huge scale: over 81 lakh complaints in H1 2026 and about 60,000 calls a day. The backlog swings with campaigns, peaking at 6.36 lakh pending (Aug 2026), with 1.77 lakh older than 100 days (Jul 2026), and Revenue accounts for the most pending complaints. The official resolution rate (97%) is far above the satisfied-closure rate (about 72%), and over a quarter of complaints are "force-closed". Duplicate and repeat complainants are an acknowledged problem, as are closures made without action. This gap between volume and quality is a strong fit for AI triage, dedup, routing and closure verification.

### Cited Findings
- From January to 1 July 2026, over 81 lakh complaints were logged on CM Helpline. Over 1.77 lakh were pending more than 100 days, over 200 were never attended, and about 1.92 lakh were past deadline at escalation levels L-3/L-4. — [Amar Ujala, 1 Jul 2026](https://www.amarujala.com/madhya-pradesh/bhopal/mp-news-public-grievance-hearings-stalled-1-77-lakh-complaints-pending-on-the-cm-helpline-for-over-three-mon-2026-07-01)
- By department (Jul 2026): Revenue had over 1.02 lakh pending (over 30,000 older than 100 days), and Home over 54,000 (about 16,000 older than 100 days). Home complaints are mostly FIRs not registered, delayed investigations and arrests not made. Urban Development has "thousands" pending on sanitation, sewage, drinking water, housing, roads and illegal colonies. Revenue says some cases take time because they are "policy-related". — [Amar Ujala, 1 Jul 2026](https://www.amarujala.com/madhya-pradesh/bhopal/mp-news-public-grievance-hearings-stalled-1-77-lakh-complaints-pending-on-the-cm-helpline-for-over-three-mon-2026-07-01)
- Under the CM's "Jan Vishwas Abhiyan" campaign, pending CM Helpline complaints fell from 6,36,302 (1 Aug 2026) to 2,58,620 (25 Aug 2026), and those older than 100 days fell from 2,01,828 to 1,37,553. Over 1.5 lakh were disposed of on a single day (25 Aug). Pending Public Services Guarantee Act cases fell from about 4.46 lakh to 2.99 lakh. The article reports suspensions and show-cause notices but no check on the quality of resolutions. — [Free Press Journal, 28 Aug 2026](https://www.freepressjournal.in/bhopal/cm-yadavs-jan-vishwas-abhiyan-puts-officers-on-toes-pending-complaints-tumble-across-mp)
- In Oct 2024, about 60,000 calls a day came in on 181. The government claimed 97.3% resolved and 2.7% pending, but only about 72% were closed "with satisfaction". Some individuals file 5 to 10 complaints a day, and the government was considering blocking them for the day. — [Free Press Journal, 5 Oct 2024](https://www.freepressjournal.in/bhopal/mp-people-making-5-10-complaints-per-day-on-cm-helpline-may-be-blocked)
- Forced closures: a study of 900 force-closed complaints across 9 districts found 45% closed as "necessary action taken" (often sanctioned but not completed) and 29% closed as invalid, false or ineligible. Roughly 74% of forced or special closures fell into these two buckets. This is cited via a third-party directory and was not verified against the original government document. — [GetNyay directory](https://getnyay.in/directory/cm-helpline-madhya-pradesh)
- Bhopal: officers are reportedly "closing complaints without action" instead of resolving them. Over 2,000 Bhopal Municipal Corporation complaints were pending on the CM Helpline. — [Free Press Journal](https://www.freepressjournal.in/bhopal/bhopal-news-over-2000-bmc-related-plaints-pending-in-cm-helpline)
- A complainant accused a Janpad investigating officer of submitting a fabricated report to the CM Helpline that concealed facts (Alot / Ratlam). — [Free Press Journal](https://www.freepressjournal.in/indore/mp-janpad-officials-accused-of-fabricating-report); see also [Alot officials "making mockery of CM Helpline"](https://www.freepressjournal.in/indore/alot-janpad-panchayat-officials-accused-of-making-mockery-of-cm-helpline)
- Officials say some people file fake complaints to blackmail or pressure them. The Public Service Management Department asked districts for lists of such complainants. — [Free Press Journal](https://www.freepressjournal.in/bhopal/mp-govt-to-act-strictly-against-those-who-file-fake-plaints-and-blackmail-officers-on-cm-helpline)
- District collectors enforce through punitive measures, for example a Jabalpur collector withholding salaries over complaints pending more than 100 days, and show-cause notices to SDMs. — [Tribune](https://www.tribuneindia.com/news/nation/jabalpur-collector-orders-to-withhold-own-salary-over-failure-to-dispose-of-pending-complaints-355479/amp); [FPJ](https://www.freepressjournal.in/amp/bhopal/collector-issues-show-cause-notice-to-eight-officials-including-two-sdms-for-failing-to-address-cm-helpline-complaints)
- Escalation runs on a tiered L1 to L4 ladder with about 7 days per level (third-party description). — [GetNyay](https://getnyay.in/directory/cm-helpline-madhya-pradesh)
- CM Helpline channels: 181 voice line (7:30am to 11pm), web portal, and a reported WhatsApp number (7552555582). These come from aggregator sites, not the official portal. — [IndiaCustomerCare](https://g.indiacustomercare.com/cm-helpline-madhya-pradesh)
- IMC's grievance page (undated) shows 7,14,567 complaints registered, 71,225 closed and 2,343 pending. These totals do not reconcile, and the page does not define "closed". — [IMC Grievance page](https://imcindore.mp.gov.in/grievance)
- In 2026 the MP High Court asked IMC to report how many complaints were received, addressed and pending, in the context of Indore's traffic crisis. — [Dainik Jagran English](https://english.dainikjagranmpcg.com/states/madhya-pradesh/indore-traffic-crisis-high-court-questions-authorities/article-38367)
- Indore 311 app (EverythingCivic): Play Store reviews include complaints that issues were moved to "done" without being fixed. This is anecdotal. — [Google Play](https://play.google.com/store/apps/details?id=com.everythingcivic.indore&amp%3Bhl=en_GB)
- A JSI / USAID Building Healthy Cities assessment (2018 to 2021, older data) described 311 closures as tied to complainant satisfaction and found 311 users reached resolution more often than CM Helpline users. — [JSI Citizen Participation Indore Journey Map](https://publications.jsi.com/JSIInternet/Inc/Common/_download_pub.cfm?id=23138&lid=3); [JSI Assessment](https://publications.jsi.com/JSIInternet/Inc/Common/_download_pub.cfm?id=23212&lid=3)

### Inferences
- The backlog behaves like a sawtooth: it builds to about 6 lakh and is then cleared by campaign-driven mass disposal (1.5 lakh in one day). A one-day disposal at that scale makes low-quality or "paper" closures very likely, consistent with the 28% unsatisfied-closure gap and the forced-closure study. An AI "closure auditor" that checks whether the action-taken report actually addresses the complaint, flags boilerplate ATRs and calls the citizen back for verification would be demoable and fills a gap the government's own metrics expose.
- Repeat and duplicate complaints (5 to 10 a day per person) plus geographically clustered civic complaints (water, sewage) suggest a clear use case for semantic dedup and geo-clustering. It would collapse duplicates into one "incident", surface hotspots, and separate habitual or blackmail complaints from genuine repeat complaints that signal unresolved issues.
- Revenue accounts for the most pending complaints and Home for the second most. Revenue complaints often concern pending mutation or demarcation, so grievance triage and revenue-case tracking are linked problems (see section 3).

### Gaps
- I found no official, recent CM Helpline dashboard export with category-wise closure-quality or reopen rates. The portal (cmhelpline.mp.gov.in) was not fetched.
- The original forced-closure study (900 complaints, 9 districts) was not located, so the date and authoring agency are unknown.
- I found no data on Jan Sunwai (weekly collector hearings) volumes or outcomes in Indore.
- I found no reliable recent statistics for IMC 311 (response time, reopen rate).

## 2. Welfare scheme access: Samagra eKYC, Ladli Behna, PDS ration, pensions (exclusion and document failures)

### Takeaway
In 2025 and 2026, MP made Aadhaar eKYC on the Samagra portal mandatory for all state schemes. This put lakhs of beneficiaries on hold: 3 lakh+ elderly pensions were paused, about 41 lakh NFSA ration beneficiaries had pending KYC, and Ladli Behna beneficiaries were removed for eKYC, age or "ineligible" flags. The biometric-failure groups (elderly, under-5 children, migrants, disabled people) are exactly those with the least digital access. The system is built to remove fraud, not to recover legitimate claimants.

### Cited Findings
- In June 2025, MP made Samagra eKYC mandatory to continue receiving benefits, including Ladli Behna payments, as a crackdown on duplicate or fraudulent Samagra IDs. — [OBNews](https://www.obnews.co/Index/newsDetail/id/10807263.html?val=84d20a641eb0b63dc0c7f6334b1f0363); [FPJ: eKYC of Samagra ID a must](https://www.freepressjournal.in/bhopal/mp-updates-now-e-kyc-of-samagra-id-a-must-to-access-government-schemes-facilities-first-ac-added-to-bhind-gwalior-trains)
- Pensions: more than 3 lakh elderly people's pensions were put on hold for not completing Aadhaar eKYC on Samagra by 31 Aug 2025. The verification list covered 56 lakh elderly beneficiaries. Officials acknowledged that beneficiaries "unable to move… due to old age or disability" may fail eKYC (an SOP dated 27 Jan 2025 covers them). Verification was still incomplete two months after the deadline. — [Dainik Jagran MP-CG, 14 Sep 2025](https://english.dainikjagranmpcg.com/states/madhya-pradesh/pension-of-over-3-lakh-elderly-halted-in-mp/article-4889)
- PDS / NFSA: MP has 1.31 crore ration cards and 5.35 crore NFSA beneficiaries, of whom 4.94 crore had completed KYC, leaving about 41 lakh pending (Nov 2025). The Food and Civil Supplies director named the pending groups as children under 5, elderly people whose fingerprints are not captured, and migrants. An unnamed officer said political parties obstruct deletion drives. — [Free Press Journal, 29 Nov 2025](https://www.freepressjournal.in/bhopal/mp-news-40-lakh-ineligible-people-getting-rations-in-state-kyc-has-not-been-done-until-october-31)
- A ration verification drive removed over 34 lakh ineligible beneficiaries and added 14 lakh eligible families (per search snippet of an FPJ report; not fetched). — [FPJ CM review of food & civil supplies](https://www.freepressjournal.in/amp/bhopal/mp-news-cm-mohan-yadav-reviews-food-civil-supplies-in-khujuraho-praises-e-kyc-orders-timley-grains-distribution-to-eligible-beneficiaries)
- Samagra eKYC progress in an Indore-region report: over 7 lakh completed "despite Aadhaar and mobile number challenges", with about 30% still pending around Sep 2025 (search snippet). — [FPJ Indore](https://www.freepressjournal.in/indore/mp-over-seven-lakh-complete-e-kyc-despite-aadhaar-and-mobile-number-challenges)
- Khandwa: about 3.80 lakh eKYC cases still pending, 74,000 of them in the municipal corporation area (Patrika headline, Oct 2026; full text not verified). — [Patrika Khandwa](https://www.patrika.com/khandwa-news/e-kyc-20967577)
- Ladli Behna: 10,963 women were dropped from the scheme (2025). Women turning 60 are removed automatically, and some lost payments after Samagra IDs were deleted or failed eKYC. In Chhindwara the portal showed 690 "ineligible" and 646 "deceased" women. — [Patrika](https://www.patrika.com/en/news-bulletin/ladli-behna-yojana-madhya-pradesh-10963-women-dropped-out-from-the-scheme-in-madhya-pradesh-19553717); [CMV360 (aggregator)](https://www.cmv360.com/tractors/news/ladli-behna-yojana-2025-these-women-will-miss-the-29th-installment)
- The Samagra database holds records of about 8 crore MP citizens. A reported data breach was under cyber-police investigation. — [Free Press Journal](https://www.freepressjournal.in/bhopal/samagra-data-breach-raises-security-concerns-over-8-crore-mp-citizens-records)
- Samagra is the State Citizen Database (SCD) used as the eligibility backbone for state DBT schemes. — [NeGD State Directory: Samagra SCD](https://negd.gov.in/isl/Directory/statedata/185)
- For context (not MP), Maharashtra's analogous Ladki Bahin scheme removed tens of lakhs (reports range from 65 to 92 lakh), about 62 lakh of them attributed to incomplete eKYC. This shows the same eKYC-gating pattern at larger scale. — [Swarajya](https://swarajyamag.com/politics/has-the-era-of-freebies-peaked-what-the-removal-of-92-lakh-ladki-bahin-beneficiaries-reveals)

### Inferences
- The pain is "silent exclusion": payments stop, and the citizen often learns only when the money does not arrive. They must then work out whether the cause is Samagra eKYC, Aadhaar-mobile mismatch, bank-Aadhaar seeding, an age flag or a duplicate-ID flag, and fix it through kiosks or offices. A Hindi voice or WhatsApp agent that takes a Samagra ID or phone number, diagnoses the likely failure reason, and generates a step-by-step fix or doorstep-eKYC request is demoable. Demo it on mock data, since there is no public API.
- The most affected groups (elderly, disabled, migrants, under-5s) are least able to use apps, which argues for a voice-first, assisted mode (Anganwadi or ASHA workers, CSC operators) rather than a citizen-only app.
- Government systems optimise for removing ineligible and fake entries (fraud control). No tool I found proactively finds excluded eligible people or tracks re-inclusion, and that is the gap.

### Gaps
- I found no official count of eligible people wrongly excluded (as opposed to "on hold"), nor re-inclusion rates after eKYC.
- I found no 2025 to 2026 data on Ayushman card enrolment gaps in MP.
- No source quantified CSC / MP Online kiosk fees or middleman charges for eKYC or scheme applications in MP; this needs targeted local reporting.
- The current Ladli Behna beneficiary total and the cumulative number dropped (state-level) were not confirmed from an official source.

## 3. Land records and revenue: RCMS, namantaran, batwara, Sampada 2.0, SVAMITVA

### Takeaway
Revenue is the single largest source of CM Helpline backlog: over 1.02 lakh pending complaints (Jul 2026). Revenue courts have historically low disposal rates; mutation disposal in one division was only 40 to 57%. RCMS data is incomplete, with thousands of cases never entered. The Sampada 2.0 e-registry launched with glitches and OTP or trust friction, and the SVAMITVA portal is reported as unreliable. This is a high-pain, document-heavy domain where AI document understanding could help, but integration is hard.

### Cited Findings
- Revenue complaints: over 1.02 lakh pending on CM Helpline, over 30,000 older than 100 days (Jul 2026). — [Amar Ujala](https://www.amarujala.com/madhya-pradesh/bhopal/mp-news-public-grievance-hearings-stalled-1-77-lakh-complaints-pending-on-the-cm-helpline-for-over-three-mon-2026-07-01)
- Jabalpur division (May 2025): 74,007 revenue cases disposed in a month. The overall disposal rate rose from 34% to 58%, and namantaran (mutation) disposal from 40% to 57%, after a special drive by the divisional commissioner. — [Free Press Journal](https://www.freepressjournal.in/bhopal/madhya-pradesh-74k-revenue-cases-resolved-in-jabalpur-division-in-may)
- Ratlam district: 6,869 ongoing revenue-court cases had not been entered in RCMS, and the collector ordered an immediate update (2026). — [Free Press Journal Indore](https://www.freepressjournal.in/indore/6869-revenue-cases-missing-from-rcms-in-mps-ratlam-collector-orders-immediate-update)
- RCMS (Revenue Case Management System) went live in MP on 1 Oct 2016 for online registration and tracking of revenue cases, including mutation, partition (batwara) and demarcation. — [mpbhulekhinfo (third-party guide)](https://mpbhulekhinfo.com/rcms-mp-revenue-case/); [Legiscore](https://legiscore.in/records/madhya-pradesh/revenue-court)
- Sampada 2.0 (Indore, Dec 2024): buyers were unable to complete registration on the new portal, and registrations ran at less than half of the 50 minimum slots per sub-registrar. People fell back to Sampada 1.0, where slots had been cut from 54 to 18 a day, causing 8 to 10 day waits across 22 sub-registrars. There was friction because buyers would not share OTPs with advocates, who said the portal was "launched in a hurry". — [Free Press Journal Indore, 15 Dec 2024](https://www.freepressjournal.in/indore/mp-glitches-in-sampada-20-cause-heartburn-for-property-buyers)
- Sampada 1.0 was shut from 1 Apr 2025, after which registry runs only on Sampada 2.0. — [Amar Ujala, 31 Mar 2025](https://www.amarujala.com/madhya-pradesh/bhopal/mp-news-sampada-1-portal-will-be-closed-in-the-state-from-april-1-registry-will-be-done-on-sampada-2-only-2025-03-31)
- Registration was shut for several days (23 to 26 Jan) after a statewide strike of service providers and registration advocates, with engineers fixing faulty-payment complaints. The year is unclear. — [FPJ](https://www.freepressjournal.in/indore/no-e-registration-from-jan-23-26)
- Older CAG audit (Sampada 1.0 era): of 3,360 complaints received in SAMPADA, 2,534 remained unresolved. This is old data and is flagged as such. — [CAG IT audit PDF](https://cag.gov.in/uploads/icisa_it_reports/9d27a0074a6e201beaa1423fcfe57af6.pdf)
- SVAMITVA portal (Alot, Ratlam, Oct 2026): a 10-minute task takes hours because of server failures, inaccessible lists and missing Aadhaar OTPs. — [Free Press Journal Indore](https://www.freepressjournal.in/indore/10-minute-work-takes-hours-svamitva-portal-glitches-leave-farmers-frustrated-in-mps-alot)

### Inferences
- Revenue grievances are often status-opacity problems: "where is my mutation?", "why is the tehsildar not deciding?". An AI assistant that reads RCMS case status, Khasra or B-1 extracts and order sheets (Hindi PDFs or scans), and explains the next legal step and statutory timeline in plain Hindi is demoable using sample documents.
- RCMS data incompleteness (cases not entered) limits any analytics prototype. A "missing-case reconciler" that compares a tehsil's physical cause-list or registers against RCMS is possible, but it is less demoable without real data.
- Land registry or Sampada is a higher-stakes, legally sensitive area with entrenched intermediaries (advocates, service providers). That makes it a harder hackathon target than grievance or welfare.

### Gaps
- I found no statewide count of pending revenue cases (namantaran or batwara) in MP for 2025 to 2026. The RCMS dashboard was not fetched.
- I found no data on mutation turnaround time against Lok Seva Guarantee timelines.
- There is no recent (2025 to 2026) independent assessment of Sampada 2.0 performance after the Sampada 1.0 shutdown.

## 4. IMC property tax, water tax, building permission

### Takeaway
IMC revenue is rising (about Rs 1,087 crore in FY26), yet a large tax base still does not pay. In one ward only 55% of properties pay, and Lok Adalat waivers recover about Rs 100 crore in a single day, which signals large chronic arrears. The CAG flagged Rs 470 crore in water tax dues and 30 to 70% non-revenue water in Indore and Bhopal, though that is old data.

### Cited Findings
- IMC revenue in FY 2025-26 was about Rs 1,086.92 crore, up from about Rs 932 crore, from property tax, water cess and bulk water charges. A separate budget report lists Rs 571 crore property tax collected in 2025-26, but it is unclear whether this is the full year. — [Free Press Journal](https://www.freepressjournal.in/indore/indore-news-indore-municipal-corporation-revenue-up-155-crore-to-108-crore-in-fy26)
- In FY 2024-25 IMC crossed Rs 1,000 crore in tax collection, up 27.5% year on year. — [Free Press Journal](https://www.freepressjournal.in/indore/indore-sets-new-record-imc-crosses-1000-crores-in-tax-collection-up-275-from-last-year)
- National Lok Adalat (Dec 2025): about 16,759 to 19,952 defaulters paid about Rs 99 to 103 crore of property tax arrears in one day after surcharge relief. Reports differ on the exact figures. — [FPJ: Lok Adalat fills IMC's coffers with Rs 101 crore](https://www.freepressjournal.in/indore/indore-news-lok-adalat-fills-cash-strapped-imcs-coppers-with-101-crore); [FPJ: Record Rs 103 crore](https://www.freepressjournal.in/amp/indore/indore-news-imc-collects-record-103-crore-in-national-lok-adalat-ranks-first-in-state)
- Ward 82: of 7,185 properties, only 3,924 (about 55%) pay property tax. — [Free Press Journal](https://www.freepressjournal.in/amp/indore/indore-news-out-of-7185-properties-only-3924-paying-taxes-in-ward-82)
- In June 2025 IMC planned a crackdown on property tax defaulters owing over Rs 50,000. — [FPJ](https://www.freepressjournal.in/indore/indore-imc-to-crackdown-on-property-tax-defaulters-owing-over-50k)
- CAG 2019 report on Bhopal and Indore water management (data 2013 to 2018, older): daily supply in only 4 Indore zones, 5.3 lakh of 9.41 lakh families with tap connections across both cities, 22 to 108 days to control leaks, 4,481 unfit samples, NRW of 30 to 70%, and Rs 470 crore water tax dues across both cities. The recommendations reportedly saw no action. — [Down To Earth](https://www.downtoearth.org.in/water/contaminated-drinking-water-case-cag-report-found-serious-flaws-but-indore-remained-unconcerned)

### Inferences
- Property-tax enumeration gaps (unassessed or under-assessed properties) are a known AI use case: satellite or drone imagery against the tax register. But this is a revenue-side tool for IMC, not a citizen pain point, and it is harder to demo convincingly in 36 to 48 hours.
- Tax-dispute and assessment-correction grievances exist, but I found no quantified data.

### Gaps
- I found no data on the IMC building-permission (ABPAS / online building permission) approval time or backlog.
- There is no reconciled figure for total outstanding property tax or water tax arrears for IMC in 2025 to 2026.
- I found no data on property tax assessment disputes or appeals volume.

## 5. Indore Smart City / ICCC

### Takeaway
Indore's ICCC (among India's first, on a shared MP cloud ICCC for 7 smart cities) integrates CCTV, adaptive traffic, SCADA for STPs, solid waste and Indore 311 grievance data. I found no public evidence that it monitors drinking-water quality or uses complaint clustering for early warning. The Bhagirathpura outbreak suggests it did not act as an early warning system.

### Cited Findings
- Indore Smart City set up an ICCC that ingests STP SCADA, solid waste management and the Indore 311 grievance system, alongside CCTV-based public safety and adaptive traffic management. — [Indore Smart City: ICCC](https://www.smartcityindore.org/pan-city-initiative/)
- MP's first ICCC was designed as a shared cloud setup serving all 7 MP smart cities: Bhopal, Indore, Ujjain, Gwalior, Jabalpur, Satna and Sagar. — [The Better India](https://www.thebetterindia.com/140579/madhya-pradesh-1st-smart-city-control-centre/amp/)
- MoHUA's ICCC Maturity Assessment Framework 2.0 evaluates data acquisition, analytics and correlation, and command and control. I found no Indore-specific score. — [MoHUA IMAF 2.0](https://mohua.gov.in/dataSmartCities/uploads/resource/resourceDoc/Resource_Doc_1723187799_ICCC_Maturity_Assessment_Framework_(IMAF)_2.0.pdf)

### Inferences
- Because 311 data already flows into the ICCC, the missing layer is analytics on complaint text and location: detecting a spike of "dirty, smelly water" complaints in one mohalla and raising an outbreak alert. This is a well-scoped, demoable AI prototype with high narrative impact in Indore after Bhagirathpura.

### Gaps
- I found no audit or press coverage of ICCC uptime, CCTV functionality or data-integration failures in Indore.
- I did not find any open-data API for Indore 311 or ICCC feeds, so a prototype would need synthetic data.

## 6. Indore-specific failure case: Bhagirathpura contaminated water deaths (Dec 2025 to Jan 2026)

### Takeaway
In "India's cleanest city", sewage from a police-outpost toilet with no septic tank entered a drinking-water pipeline in Bhagirathpura. Residents reported discoloured, foul water from mid-December 2025, and NHRC noted that "no action was taken." The outbreak caused 1,400+ gastrointestinal cases and 200 to 270 hospitalisations. Deaths are disputed: 15 per the medical panel, 8 per the state, 23 or more per local media. The municipal commissioner was removed, and the High Court appointed an inquiry commission. This is the clearest evidence linking slow complaint response to civic harm in Indore.

### Cited Findings
- NHRC took suo motu cognizance of 7 deaths and 40+ hospitalised, noting residents had complained "for several days" and "no action was taken". — [NHRC press release](https://nhrc.nic.in/media/press-release/nhrc,-india-takes-suo-motu-cognizance-of-the-reported-death-of-7-persons-after-consuming-contaminated-water-being-supplied-in-the-bhagirathpura-area-of-indore-district,-madhya-pradesh:-over-40-people-hospitalised)
- Timeline: residents noticed discoloured, foul-smelling water in mid-December 2025 and reported it to civic officials. Illness began on 27 Dec, and the mayor confirmed 3 deaths on 29 Dec, with over 1,400 people symptomatic. Door-to-door screening of about 40,000 residents found 2,456 suspected cases. On 3 Jan 2026, about 200 were hospitalised (32 in ICU) and the municipal commissioner was removed. — [Wikipedia: 2025 Indore drinking water contamination](https://en.wikipedia.org/wiki/2025_Indore_drinking_water_contamination); [TOI, 3 Jan 2026](https://timesofindia.indiatimes.com/india/indore-water-contamination-200-still-hospitalised-32-in-icus-municipal-commissioner-removed/articleshow/126313190.cms)
- Cause: a police outpost toilet without a septic tank drained into a pit dug directly over a drinking-water pipeline. — [Economic Times](https://economictimes.indiatimes.com/news/india/indore-water-contamination-how-a-police-outpost-toilet-open-drain-poisoned-drinking-water/articleshow/126333076.cms?from=mdr); [Gulf News](https://gulfnews.com/world/asia/india/indore-water-horror-police-outpost-toilet-withoutseptic-tank-linked-to-10-deaths-1.500398092)
- Lab tests confirmed bacterial contamination in 26 Indore water samples. — [The Hindu](https://web.archive.org/web/20260101171918/https://www.thehindu.com/news/national/madhya-pradesh/test-report-confirms-bacterial-contamination-in-26-indore-water-samples/article70461097.ece)
- The death toll is disputed: the medical panel said 15 ([The Hindu, 14 Jan 2026](https://www.thehindu.com/news/national/madhya-pradesh/indore-water-contamination-medical-panel-pegs-death-toll-at-15/article70509952.ece)), and the state's status report to the HC on 2 Jan 2026 recorded only 4 ([Down To Earth](https://www.downtoearth.org.in/water/contaminated-drinking-water-case-cag-report-found-serious-flaws-but-indore-remained-unconcerned)). A government audit presented to the HC listed 23 gastroenteritis deaths, 16 possibly linked to the water, and the Wikipedia infobox says 32 as of 20 Feb 2026 (unexplained). — [Wikipedia](https://en.wikipedia.org/wiki/2025_Indore_drinking_water_contamination)
- Accountability: a zonal officer and an assistant engineer were suspended, a deputy engineer was removed, and a 3-member inquiry was set up. The MP High Court Indore bench set up a commission of inquiry headed by a former HC judge (Jan 2026). — [News On AIR, 31 Dec 2025](https://www.newsonair.gov.in/five-dead-over-35-hospitalised-after-consuming-contaminated-water-in-indores-bhagirathpura); [News On AIR, 28 Jan 2026](https://www.newsonair.gov.in/madhya-pradesh-hc-sets-up-commission-of-inquiry-to-investigate-water-contamination-issue-in-bhagirathpura/)
- A Congress leader claimed residents had complained for about 8 months. This is a political claim, not verified. — [Deccan Herald](https://www.deccanherald.com/amp/story/india%2Fmadhya-pradesh%2Findore-water-contamination-congress-seeks-judicial-probe-vijayvargiyas-sacking-case-against-mayor-3851395)
- After the outbreak, the district collector said leaks in the 3,000 km supply network were repaired. — [Wikipedia](https://en.wikipedia.org/wiki/2025_Indore_drinking_water_contamination)

### Inferences
- The failure was not a lack of complaint channels (311, CM Helpline 181, councillors, WhatsApp all exist). It was the lack of signal aggregation and escalation: scattered "dirty water" complaints from one locality were not recognised as a public-health emergency. An AI that clusters complaints by location and meaning, cross-references with health signals (OPD diarrhoea spikes, IDSP-style data) and auto-escalates is directly motivated by this event.

### Gaps
- I could not confirm which channels (311, 181, councillor) Bhagirathpura residents used, how many complaints were filed, or how they were closed. The HC commission findings were not located.

## 7. Language, literacy and digital divide; CSC / MP Online kiosks and middlemen

### Takeaway
The evidence is indirect but consistent. Biometric and OTP-dependent flows (Samagra eKYC, Sampada OTP, SVAMITVA Aadhaar OTP) fail for the elderly, the disabled, migrants and people without Aadhaar-linked mobiles, which forces dependence on intermediaries such as advocates, kiosk operators and officials. I found no quantified data on middleman fees.

### Cited Findings
- eKYC progress was reported "despite Aadhaar and mobile number challenges" (Indore region). — [FPJ Indore](https://www.freepressjournal.in/indore/mp-over-seven-lakh-complete-e-kyc-despite-aadhaar-and-mobile-number-challenges)
- Elderly people without captured fingerprints, under-5 children and migrants make up the ration KYC backlog. — [FPJ, Nov 2025](https://www.freepressjournal.in/bhopal/mp-news-40-lakh-ineligible-people-getting-rations-in-state-kyc-has-not-been-done-until-october-31)
- Officials acknowledged that elderly or disabled pensioners unable to travel may not complete eKYC. — [Dainik Jagran MP-CG](https://english.dainikjagranmpcg.com/states/madhya-pradesh/pension-of-over-3-lakh-elderly-halted-in-mp/article-4889)
- Sampada 2.0: buyers were reluctant to share OTPs with the advocates who execute registrations, which shows the intermediary dependence. — [FPJ Indore](https://www.freepressjournal.in/indore/mp-glitches-in-sampada-20-cause-heartburn-for-property-buyers)
- SVAMITVA: missing Aadhaar OTPs and server failures. — [FPJ Indore](https://www.freepressjournal.in/indore/10-minute-work-takes-hours-svamitva-portal-glitches-leave-farmers-frustrated-in-mps-alot)
- Nationally, Aadhaar eKYC has been linked to the "silent shrinking" of the rural MGNREGA workforce (not MP-specific). — [The Wire](https://m.thewire.in/article/government/the-aadhaar-e-kyc-has-led-to-the-silent-shrinking-of-indias-rural-workforce)

### Inferences
- A Hindi or Malvi/Nimadi voice-first assistant usable by an assisting worker (CSC operator, Anganwadi worker, ward volunteer) addresses the actual excluded population better than a smartphone-only app.

### Gaps
- No MP-specific data on CSC / MP Online kiosk charges, middleman fees or literacy-linked failure rates.
- No data on the share of CM Helpline complaints filed via voice versus app versus web, or by language.

## 8. Existing govtech tools and why they fall short

### Takeaway
The pieces exist: CM Helpline (181, web, WhatsApp), Indore 311, RCMS, Sampada 2.0, the Samagra SCD, the ICCC, a Bhashini MoU (Jan 2026) and a national DARPG and Bhashini voice grievance bot (May 2026). They are intake and recording systems. None I found does closure-quality verification, duplicate or cluster detection, proactive exclusion recovery, or plain-language case explanation.

### Cited Findings
- MP signed an MoU with the Digital India BHASHINI Division (Jan 2026, MP Regional AI Impact Conference, Bhopal) to deploy translation APIs and AI tools across government portals, and plans a State AI Policy. — [PSU Connect](https://www.psuconnect.in/news/madhya-pradesh-govt-signs-mou-with-digital-india-bhashini-to-enable-multilingual-ai-governance); [Adda247](https://currentaffairs.adda247.com/madhya-pradesh-signs-mou-with-digital-india-bhashini-to-boost-multilingual-ai-governance/)
- In May 2026, the Centre (DARPG with Bhashini) launched a voice-based AI grievance chatbot. It asks clarifying questions, identifies the authority and files the grievance automatically on CPGRAMS (national, not MP's 181). — [Business Standard](https://www.business-standard.com/amp/industry/news/centre-unveils-ai-enabled-chatbot-to-help-citizens-launch-grievances-online-126053001262_1.html)
- MeitY used Bhashini and the "Sahaiyak" AI multilingual chatbot at Maha Kumbh 2025, a precedent for event-scale Hindi voice assistance (relevant to Ujjain Simhastha 2028). — [Tribune](https://www.tribuneindia.com/news/business/meity-leveraging-bhashini-and-sahaiyak-ai-powered-multilingual-chatbot-to-assist-visitors-at-maha-kumbh-2025)
- Indore 311 is built by EverythingCivic and feeds the ICCC. — [Google Play](https://play.google.com/store/apps/details?id=com.everythingcivic.indore&amp%3Bhl=en_GB); [Indore Smart City](https://www.smartcityindore.org/pan-city-initiative/)
- Sampada 2.0 is listed in NeGD's state directory as MP's e-registry and e-stamping system. — [NeGD: Sampada 2.0](https://negd.gov.in/isl/Directory/statedata/43)

### Inferences (why existing tools fall short)
- **Intake vs. resolution.** The national DARPG bot and MP's WhatsApp channel make filing easier, which adds to volume (81 lakh in six months). Nothing addresses whether a closure is real, and the documented 97% "resolved" against 72% "satisfied" gap persists.
- **KPI gaming.** Pendency KPIs with punitive enforcement (salary withholding, suspensions) plus one-day mass disposal campaigns create incentives for force-closures. An independent AI auditor that checks ATR against complaint and calls the citizen back targets this directly.
- **No cross-complaint intelligence.** Systems treat each complaint as a ticket. Bhagirathpura shows the cost of not clustering.
- **Fraud-first welfare stack.** Samagra eKYC drives optimise deletion. There is no "find and fix my exclusion" tool for citizens or frontline workers.
- I found no evidence that eGov Foundation DIGIT, Janaagraha or Jugalbandi-style deployments are live for IMC or MP citizen services. I did not find sources confirming or denying this, so it is a gap.

### Gaps
- Janaagraha ASICS scores for Indore or Bhopal were not retrieved.
- No confirmation of eGov DIGIT or Jugalbandi deployments in MP.
- The details of MP's State AI Policy and what Bhashini has actually been integrated into (CM Helpline? Samagra?) are unknown.

## 9. Candidate problem statements best suited to a demoable AI prototype (synthesis)

### Takeaway
Ranked by evidence strength, Indore relevance and demoability:
1. **Grievance closure-quality auditor plus dedup** for CM Helpline / 311. This has the strongest quantified pain: 1.77 lakh pending over 100 days, a 6.36 lakh peak, 28% unsatisfied closures, 45% "action taken" force-closures, and 5 to 10 repeat complaints a day per person.
2. **Hyperlocal complaint geo-clustering and outbreak early warning**, motivated by Bhagirathpura (15 to 23+ deaths, 1,400+ ill, warnings ignored). It would integrate with the existing 311-to-ICCC data flow.
3. **Hindi voice "why did my benefit stop?" agent** for Samagra eKYC, Ladli Behna, pension and ration exclusions: 3 lakh+ pensions on hold, about 41 lakh ration KYC pending, Ladli Behna drops.
4. **Revenue-case explainer** (RCMS status plus Khasra/B-1 document understanding, next step and timeline in Hindi). Revenue is the #1 pending department, but there is less public data for a demo.

### Cited Findings
- See sections 1, 2, 3 and 6 for the source figures underlying each candidate. — [Amar Ujala](https://www.amarujala.com/madhya-pradesh/bhopal/mp-news-public-grievance-hearings-stalled-1-77-lakh-complaints-pending-on-the-cm-helpline-for-over-three-mon-2026-07-01); [FPJ Jan Vishwas](https://www.freepressjournal.in/bhopal/cm-yadavs-jan-vishwas-abhiyan-puts-officers-on-toes-pending-complaints-tumble-across-mp); [NHRC](https://nhrc.nic.in/media/press-release/nhrc,-india-takes-suo-motu-cognizance-of-the-reported-death-of-7-persons-after-consuming-contaminated-water-being-supplied-in-the-bhagirathpura-area-of-indore-district,-madhya-pradesh:-over-40-people-hospitalised); [Dainik Jagran pensions](https://english.dainikjagranmpcg.com/states/madhya-pradesh/pension-of-over-3-lakh-elderly-halted-in-mp/article-4889); [FPJ rations](https://www.freepressjournal.in/bhopal/mp-news-40-lakh-ineligible-people-getting-rations-in-state-kyc-has-not-been-done-until-october-31)

### Inferences
- Candidates 1 and 2 can be combined into one "civic signal intelligence" layer over 311 and 181. It would take raw Hindi or Hinglish complaint text and voice notes, dedup and cluster them, flag public-health clusters, and audit closures with citizen callback. It can be demoed with synthetic Indore-ward data in a hackathon timeframe.
- Candidate 3 has the most sympathetic users and a clear Bhashini tie-in, but no public API exists for Samagra status, so the demo must use mocked eligibility rules and data. Data privacy is a concern given the reported Samagra breach.
- None of these require government integration to demo, but real deployment needs IMC, PSM department or Samagra data-sharing. Judges will likely probe this.

### Gaps
- No open dataset of CM Helpline or 311 complaint text was found for training or demo; synthetic data will be needed.
- No primary user research (citizen or official interviews) is in these notes.
