"""Bill -> affected stocks. Written from bill titles and official summaries BEFORE pulling prices for the big study.
sign +1: helped if the bill advances. -1: hurt. sector = ETF removed along with SPY ('' = SPY only).
Hand judgement: these are the companies whose revenue, cost or competition the text most directly touches."""
M = """
# --- crypto and payments
S1582-119|+|COIN CRCL HOOD|IWM|GENIUS stablecoin law
S1582-119|-|V MA|XLF|GENIUS stablecoin law (card networks)
HR3633-119|+|COIN CRCL HOOD MSTR|IWM|CLARITY crypto market structure
HR4763-118|+|COIN HOOD MSTR|IWM|FIT21 crypto market structure
HJRES109-118|+|COIN HOOD BK STT|IWM|Repeal SEC crypto custody bulletin
HR1919-119|+|COIN CRCL|IWM|Ban on Fed digital dollar
HR5403-118|+|COIN|IWM|Ban on Fed digital dollar (2024)
SJRES3-119|+|COIN HOOD|IWM|Repeal IRS DeFi broker rule
HJRES25-119|+|COIN HOOD|IWM|Repeal IRS DeFi broker rule
SJRES28-119|+|PYPL XYZ GOOGL AAPL|XLK|Repeal CFPB payment-app oversight
# --- banks, lenders, insurers, exchanges
S2155-115|+|ZION CFG KEY RF FITB HBAN MTB ALLY|XLF|Bank deregulation (S.2155)
HR10-115|+|BAC C JPM GS MS ZION|XLF|Financial CHOICE Act
HR3312-115|+|ZION CFG KEY RF FITB HBAN|XLF|Replace $50B bank threshold
HR6392-114|+|ZION CFG KEY RF FITB HBAN|XLF|Replace $50B bank threshold (2016)
HR4790-115|+|GS MS JPM C BAC|XLF|Volcker rule relief
HR4293-115|+|GS MS JPM C BAC|XLF|Stress test relief
HR4296-115|+|JPM BAC C WFC|XLF|Operational risk capital relief
HR992-113|+|JPM C BAC GS MS|XLF|Swaps push-out relief
HR37-114|+|JPM C BAC GS MS|XLF|Volcker and swaps relief
HR5461-113|+|MET PRU LNC|XLF|Insurer capital standards fix
HJRES111-115|+|JPM C BAC WFC COF SYF|XLF|Repeal CFPB arbitration rule
SJRES57-115|+|ALLY COF SAN|XLF|Repeal CFPB auto lending guidance
HR1737-114|+|ALLY COF SAN|XLF|Reform CFPB auto lending guidance
SJRES18-119|+|BAC JPM WFC TFC RF|XLF|Repeal CFPB overdraft cap
SJRES130-119|-|BAC JPM WFC TFC RF|XLF|Block withdrawal of overdraft guidance
SJRES13-119|+|TFC FITB PNC USB CFG|XLF|Repeal bank merger policy
SJRES32-118|+|LC WFC BAC USB|XLF|Repeal small-business lending data rule
SJRES15-117|-|ENVA LC OPRT CURO|XLF|Repeal true-lender rule
HR2547-117|-|ECPG PRAA|XLF|Debt collection limits
SJRES141-119|-|ECPG PRAA|XLF|Medical debt collection rule fight
HR3621-116|-|EFX TRU FICO|XLF|Credit reporting overhaul
HR5332-116|-|EFX TRU|XLF|Credit bureau portal
HR6955-119|+|ZION RF KEY HBAN CFG|XLF|Main Street Capital Access Act
HR3234-119|+|ZION RF KEY HBAN|XLF|Reciprocal deposits relief
HR5317-119|+|ZION RF KEY HBAN|XLF|Community bank deposit access
HR26-114|+|TRV CB AIG HIG|XLF|Terrorism risk insurance renewal (2015)
S2244-113|+|TRV CB AIG HIG|XLF|Terrorism risk insurance renewal (2014)
HR4634-116|+|TRV CB AIG HIG|XLF|Terrorism risk insurance renewal (2019)
S4395-119|+|TRV CB AIG HIG|XLF|Terrorism risk insurance renewal (2026)
HR7128-119|+|TRV CB AIG HIG|XLF|Terrorism risk insurance renewal (2026)
HR2874-115|+|ALL PGR TRV|XLF|Private flood insurance
HR2901-114|+|ALL PGR TRV|XLF|Private flood insurance (2016)
HR5424-114|+|BX KKR APO CG|XLF|Private equity adviser relief
HR1105-113|+|BX KKR APO CG|XLF|Private equity adviser relief (2013)
HR4015-115|0|MCO SPGI MSCI|XLF|Proxy adviser rules
HR4790-118|0|MSCI SPGI|XLF|Anti-ESG disclosure limits
HR1090-114|+|LPLA AMP SCHW RJF|XLF|Block fiduciary rule
HR2374-113|+|LPLA AMP SCHW RJF|XLF|Block fiduciary rule (2013)
HJRES88-114|+|LPLA AMP SCHW RJF|XLF|Overturn fiduciary rule
HR1994-116|+|VOYA PFG LNC EQH|XLF|SECURE Act retirement
HR7010-116|+|LC SQ ZION|XLF|PPP flexibility
HR3807-117|+|SYY USFD TXRH|XLY|Restaurant relief refill
# --- cannabis, tobacco, hemp
HR1595-116|+|CGC TLRY CRON CURLF GTBIF|IWM|SAFE Banking (2019)
HR1996-117|+|CGC TLRY CRON CURLF GTBIF|IWM|SAFE Banking (2021)
HR3884-116|+|CGC TLRY CRON CURLF GTBIF|IWM|MORE Act cannabis (2020)
HR3617-117|+|CGC TLRY CRON CURLF GTBIF|IWM|MORE Act cannabis (2022)
HR5657-117|+|CGC TLRY CRON|IWM|Medical marijuana research
HR2339-116|-|MO BTI|XLP|Flavored tobacco ban
# --- health
HR1628-115|-|HCA THC CYH UHS CNC MOH|XLV|ACA repeal (AHCA)
HR3762-114|-|HCA THC CYH CNC MOH|XLV|ACA repeal (2015)
HR45-113|-|HCA THC CYH CNC MOH|XLV|ACA repeal (2013)
HR596-114|-|HCA THC CYH CNC MOH|XLV|ACA repeal (2015 House)
HR1425-116|+|CNC MOH HCA THC|XLV|ACA expansion (2020)
HR986-116|+|CNC MOH HCA|XLV|Block ACA waivers
SJRES52-116|+|CNC MOH HCA|XLV|Block ACA waivers
S3385-119|+|OSCR CNC MOH HCA|XLV|Extend ACA subsidies
S3386-119|-|OSCR CNC MOH HCA|XLV|Replace ACA subsidies with accounts
HR6703-119|-|OSCR CNC MOH|XLV|House alternative to ACA subsidies
HR1834-119|+|OSCR CNC MOH HCA|XLV|Extend ACA subsidies (House)
SJRES84-119|+|OSCR CNC MOH|XLV|Overturn ACA marketplace rule
SJRES197-119|+|OSCR CNC MOH|XLV|Overturn 2027 ACA marketplace rule
HR3-116|-|PFE MRK LLY BMY ABBV AMGN|XLV|Drug price negotiation (H.R.3)
HR5376-117|-|PFE MRK LLY BMY ABBV AMGN|XLV|Inflation Reduction Act (drug pricing)
HR6833-117|-|LLY|XLV|Insulin price cap
HR987-116|+|TEVA VTRS|XLV|Generic drug access
HR1503-116|+|TEVA VTRS|XLV|Orange Book transparency
S164-117|+|TEVA VTRS|XLV|Biosimilar education
HR1629-117|-|INDV|XLV|Orphan exclusivity limits
HR34-114|+|IBB TMO ILMN VRTX|XLV|21st Century Cures
HR6-114|+|IBB TMO ILMN VRTX|XLV|21st Century Cures (House)
HR2430-115|+|IBB MDT BSX|XLV|FDA user fees
HR7667-117|+|IBB MDT BSX|XLV|FDA user fees (2022)
S204-115|+|IBB|XLV|Right to Try
HR160-114|+|MDT BSX SYK EW|XLV|Repeal medical device tax
HR184-115|+|MDT BSX SYK EW|XLV|Repeal medical device tax (2018)
HR8333-118|-|WXXWY|XLV|BIOSECURE Act
HR8333-118|+|CRL TMO DHR|XLV|BIOSECURE Act (US rivals)
HR4040-117|+|TDOC AMWL|XLV|Telehealth extension
HR2646-114|+|UHS ACHC|XLV|Mental health reform
HR6-115|+|UHS ACHC INDV|XLV|Opioid package
HR5797-115|+|UHS ACHC|XLV|Medicaid addiction beds
HR2-114|+|HCA UHS LH DGX|XLV|Medicare doc fix (MACRA)
HR5378-118|-|CVS CI UNH|XLV|PBM and hospital price transparency
HR4302-113|+|HCA LH DGX|XLV|Medicare doc fix patch
HR372-115|-|UNH CI ELV HUM|XLV|Health insurer antitrust
SJRES63-115|-|UNH|XLV|Block short-term health plans
SJRES198-119|-|UNH|XLV|Block Medicare prior-auth pilot
HR266-116|+|HCA THC UHS|XLV|COVID hospital funding
HR6074-116|+|GILD MRNA EBS|XLV|First COVID funding
S2740-116|+|PRGO HLN|XLV|Over-the-counter drug reform
# --- airlines, travel, rail, trucks, autos
HR748-116|+|DAL UAL LUV AAL CCL|XLI|CARES Act (travel aid)
HR1319-117|+|DAL UAL AAL|XLI|American Rescue Plan (airlines)
HR3935-118|0|DAL UAL AAL LUV|XLI|FAA reauthorization (2024)
HR302-115|0|DAL UAL AAL LUV|XLI|FAA reauthorization (2018)
HR4-115|0|DAL UAL AAL LUV|XLI|FAA reauthorization (2018 House)
S3580-117|-|ZIM MATX|XLI|Ocean Shipping Reform
HR4996-117|-|ZIM MATX|XLI|Ocean Shipping Reform (House)
HR749-114|0|UNP CSX NSC|XLI|Passenger rail reform
HR1435-118|+|F GM VLO|XLY|Block California gas-car ban
HR1435-118|-|TSLA RIVN|XLY|Block California gas-car ban (EVs)
HR4468-118|+|F GM|XLY|Block EPA EV-leaning tailpipe rule
HR4468-118|-|TSLA RIVN|XLY|Block EPA EV-leaning tailpipe rule (EVs)
HJRES136-118|-|TSLA RIVN|XLY|Repeal EPA tailpipe rule
HJRES88-119|-|TSLA RIVN LCID|XLY|Repeal California EV mandate
HJRES88-119|+|F GM|XLY|Repeal California EV mandate (Detroit)
HJRES87-119|+|PCAR CMI|XLI|Repeal California clean-truck rule
HJRES89-119|+|PCAR CMI|XLI|Repeal California truck NOx rule
SJRES11-118|+|PCAR CMI|XLI|Repeal EPA truck NOx rule
HJRES61-119|+|GT|XLY|Repeal tire plant emissions rule
HR3388-115|+|TSLA GM GOOGL|XLY|Self-driving car act
HR8730-119|+|TSLA GM F|XLY|Connected vehicle security (China ban)
HR7980-118|-|TSLA F GM|XLY|Tighter EV battery credit rules
SJRES38-118|-|CHPT BLNK EVGO|IWM|Buy America for EV chargers
HR7688-117|-|XOM CVX VLO MPC|XLE|Gasoline price-gouging bill
# --- energy
S1-114|+|TRP|XLE|Keystone XL approval (2015)
S2280-113|+|TRP|XLE|Keystone XL approval (Senate 2014)
HR5682-113|+|TRP|XLE|Keystone XL approval (House 2014)
HR3-113|+|TRP|XLE|Keystone XL approval (2013)
HR3-114|+|TRP|XLE|Keystone XL approval (2015 House)
HR702-114|+|EOG COP OXY DVN|XLE|Lift crude export ban
HR702-114|-|VLO MPC PSX|XLE|Lift crude export ban (refiners)
HR2029-114|+|EOG COP OXY DVN|XLE|Omnibus lifting crude export ban
HR2029-114|+|FSLR RUN SEDG|XLE|Omnibus extending solar credit
HR351-114|+|LNG|XLE|LNG export permitting
HR6-113|+|LNG|XLE|LNG export permitting (2014)
HR4606-115|+|LNG|XLE|Small-scale LNG
HR7176-118|+|LNG VG NFE|XLE|End LNG export pause
HR1949-119|+|LNG VG NEXT|XLE|LNG export permitting (2025)
HR1-118|+|COP EOG WMB KMI|XLE|Lower Energy Costs Act
HR1121-118|+|EOG DVN HAL|XLE|Protect fracking
HR26-119|+|EOG DVN HAL|XLE|Protect fracking (2025)
HR6009-118|+|OXY DVN APA|XLE|Federal oil leasing
HR6285-118|+|COP|XLE|Alaska drilling
SJRES80-119|+|COP|XLE|Reopen Alaska petroleum reserve
HJRES35-119|+|EQT AR CTRA RRC|XLE|Repeal methane fee
SJRES12-119|+|EQT AR CTRA RRC|XLE|Repeal methane fee
HR1023-118|+|EQT AR CTRA RRC|XLE|Repeal methane fee (2024)
SJRES14-117|-|EQT AR RRC DVN|XLE|Restore methane rule
HJRES36-115|+|EQT AR RRC DVN|XLE|Repeal BLM methane rule
HJRES41-115|+|XOM CVX|XLE|Repeal oil payment disclosure
HR1941-116|-|HAL SLB RIG|XLE|Offshore drilling ban
HR21-118|0|VLO MPC PSX|XLE|Limit oil reserve sales
HR1366-119|+|FCX NEM HL|XLB|Mining Regulatory Clarity (2025)
HR2925-118|+|FCX NEM HL|XLB|Mining Regulatory Clarity (2024)
HJRES140-119|+|FCX|XLB|Reopen Minnesota copper lands
HR4090-119|+|MP FCX USAR|XLB|Critical minerals dominance
HR8446-118|+|FCX MP|XLB|Critical mineral list
HJRES38-115|+|BTU ARCH|XLE|Repeal stream protection rule
HJRES130-119|+|BTU CNR|XLE|Reopen Powder River coal
HJRES104-119|+|BTU CNR|XLE|Reopen Montana coal
SJRES24-114|+|AEP SO DUK|XLU|Block Clean Power Plan
SJRES23-114|+|AEP SO DUK|XLU|Block new-plant carbon rule
HR2042-114|+|AEP SO DUK|XLU|Delay Clean Power Plan
SJRES53-116|-|AEP SO DUK|XLU|Restore Clean Power Plan
S4072-118|+|AEP SO DUK|XLU|Block EPA power rules
HR3616-119|+|VST NRG CEG|XLU|Reliable Power Act
HR3632-119|+|VST NRG CEG|XLU|Power plant retirements
HR9340-119|-|DLR EQIX CRWV APLD IREN|XLK|Data center power costs
HR9340-119|0|CEG VST NRG TLN|XLU|Data center power costs (generators)
HR4776-119|+|WMB KMI NEE PWR|XLI|SPEED permitting reform
HR3898-119|+|WMB KMI PWR|XLI|PERMIT Act water permits
HR3668-119|+|WMB KMI|XLE|Pipeline review speed-up
HR1346-119|+|GPRE ADM REX|IWM|Year-round E15 ethanol
HR1346-119|-|CVI PBF|XLE|Year-round E15 ethanol (refiners)
HR9612-119|+|LEU CCJ|XLI|Nuclear fuel enrichment
HR3978-119|+|OKLO LEU|XLI|Nuclear fuel recycling
S870-118|+|SMR LEU BWXT CCJ OKLO|XLI|ADVANCE nuclear act
HR6544-118|+|SMR LEU BWXT CCJ|XLI|House nuclear act (2024)
HR1042-118|+|LEU CCJ UEC UUUU|XLI|Russian uranium ban
S512-115|+|BWXT CCJ|XLI|Nuclear licensing reform
HR5376-117|+|ENPH SEDG RUN FSLR ARRY SHLS PLUG|IWM|Build Back Better / IRA (clean energy)
HR1-119|-|ENPH SEDG RUN FSLR ARRY SHLS PLUG|IWM|2025 tax bill (clean energy)
HR1-119|-|HCA THC CYH UHS CNC MOH|XLV|2025 tax bill (Medicaid)
HR1-119|-|TSLA RIVN|XLY|2025 tax bill (EV credit)
HR2811-118|-|ENPH SEDG RUN FSLR|IWM|Limit Save Grow (repeal IRA credits)
SJRES107-119|+|RUN FSLR NEE|IWM|Overturn wind/solar start rule
HJRES39-118|-|ENPH RUN ARRY SHLS|IWM|Restore solar tariffs
HJRES39-118|+|FSLR|IWM|Restore solar tariffs (US maker)
HR6192-118|+|WHR|XLY|Appliance rules rollback
HR4626-119|+|WHR|XLY|Appliance rules rollback (2025)
SJRES58-118|+|LII CARR TT|XLI|Repeal furnace efficiency rule
HJRES20-119|+|AOS|XLI|Repeal water heater rule
# --- infrastructure, housing, water
HR3684-117|+|VMC MLM NUE STLD CAT URI ACM PWR|XLI|Infrastructure law
HR22-114|+|VMC MLM NUE CAT URI|XLI|FAST highway act
HR5021-113|+|VMC MLM|XLI|Highway fund patch (2014)
HR2-116|+|VMC MLM CAT|XLI|Moving Forward infrastructure
HR6644-119|0|INVH AMH|XLRE|ROAD to Housing (investor limits)
HR6644-119|+|DHI LEN PHM SKY CVCO|XLY|ROAD to Housing (builders)
HR650-114|+|CVCO SKY|XLY|Manufactured housing loans
HR1699-115|+|CVCO SKY|XLY|Manufactured housing loans (2017)
HR535-116|-|MMM CC DD|XLI|PFAS cleanup act (2020)
HR2467-117|-|MMM CC DD|XLI|PFAS cleanup act (2021)
HR3080-113|+|XYL AWK MLM|XLI|Water resources 2014
S3021-115|+|XYL AWK|XLI|Water resources 2018
# --- chips, tech, telecom, media, space
HR4346-117|+|INTC MU TXN ON GFS|SMH|CHIPS Act
S1260-117|+|INTC MU TXN ON|SMH|US Innovation Act (first chips money)
HR4521-117|+|INTC MU TXN ON GFS|SMH|America COMPETES (chips)
S2228-118|+|INTC MU GFS TXN|SMH|Building Chips in America
HR2683-119|-|NVDA AMD|SMH|Remote Access Security (China cloud chips)
S6088-119|-|NVDA AMD AMAT LRCX|SMH|Export Controls Modernization
HR7521-118|+|META SNAP PINS GOOGL|XLC|TikTok ban bill
HR8038-118|+|META SNAP PINS GOOGL|XLC|TikTok divestiture in foreign aid
HR815-118|+|META SNAP PINS GOOGL|XLC|TikTok divestiture law
S2073-118|-|META SNAP PINS GOOGL|XLC|Kids Online Safety Act
HR7757-119|-|META SNAP PINS RBLX|XLC|KIDS Act
HR1865-115|-|META GOOGL MTCH|XLK|FOSTA platform liability
SJRES34-115|+|CMCSA CHTR T VZ|XLC|Repeal broadband privacy rule
SJRES52-115|-|CMCSA CHTR T VZ|XLC|Restore net neutrality
HR1644-116|-|CMCSA CHTR T VZ|XLC|Restore net neutrality (House)
HR2666-114|+|CMCSA CHTR T VZ|XLK|Ban broadband rate regulation
HR3919-117|+|CSCO CIEN|XLK|Ban Huawei/ZTE gear
HR3950-118|-|LYV|XLC|TICKET Act (2024)
HR1402-119|-|LYV|XLC|TICKET Act (2025)
HR1631-118|0|TRI|XLI|Pro Codes copyright
HR7273-119|+|RKLB LUNR LMT BA|XLI|NASA reauthorization (2026)
HR8958-118|+|RKLB LUNR LMT BA|XLI|NASA reauthorization (2024)
HR2262-114|+|LMT BA AJRD|XLI|Commercial space act
HR2864-118|+|AVAV KTOS RCAT|XLI|Ban DJI drones
HR6227-115|+|IBM GOOGL|XLK|Quantum initiative
HR139-119|0|PLAY|XLY|Permanent daylight saving
HR7888-118|+|PLTR|XLK|Surveillance law renewal
HR3843-117|-|AAPL AMZN GOOGL META|XLK|Merger fee and antitrust funding
HR5447-115|+|SIRI|XLC|Music Modernization
# --- trade, China, Russia
S945-116|-|BABA JD PDD BIDU NIO|EEM|Delist Chinese companies act
HR7440-116|-|HSBC|XLF|Hong Kong sanctions
S1838-116|-|HSBC BABA|EEM|Hong Kong human rights act
HR6256-117|-|JKS CSIQ|IWM|Uyghur forced labor ban
HR6256-117|+|FSLR|IWM|Uyghur forced labor ban (US solar)
HR6210-116|-|NKE JKS|IWM|Uyghur forced labor ban (2020)
HR5430-116|+|GM F KSU DE|XLI|USMCA trade deal
HR6968-117|+|XOM CVX OXY|XLE|Russian oil import ban
HR5334-119|+|XOM CVX OXY COP|XLE|Russia sanctions (oil)
HR5334-119|+|LEU CCJ|XLI|Russia sanctions (uranium)
HR5923-118|+|OXY DVN FANG|XLE|Iran-China oil sanctions
HR3774-118|+|OXY DVN FANG|XLE|Iran oil shipping sanctions
SJRES49-119|+|NKE WMT TGT BBY|XLY|End global tariffs (Apr 2025)
SJRES88-119|+|NKE TGT BBY|XLY|End global tariffs (Oct 2025)
SJRES37-119|+|GM F STZ|XLY|End Canada tariffs (Apr 2025)
SJRES77-119|+|GM F|XLY|End Canada tariffs (Oct 2025)
SJRES81-119|+|KDP SBUX SJM|XLP|End Brazil tariffs
HR2146-114|+|NKE BA CAT|XLI|Trade promotion authority
HR597-114|+|BA GE CAT|XLI|Export-Import Bank renewal
HR4863-116|+|BA GE|XLI|Export-Import Bank renewal (2019)
# --- defense
HR7691-117|+|LMT RTX NOC GD|XLI|Ukraine $40B package
HR8035-118|+|LMT RTX NOC GD|XLI|Ukraine $61B package
HR815-118|+|LMT RTX NOC GD|XLI|Foreign aid package (defense)
HR2913-119|+|LMT RTX NOC GD|XLI|Ukraine Support Act (2026)
HR2670-118|+|LMT NOC GD HII|XLI|Defense bill FY2024
HR5009-118|+|LMT NOC GD HII|XLI|Defense bill FY2025
S1071-119|+|LMT NOC GD HII|XLI|Defense bill FY2026
S2296-119|+|LMT NOC GD HII|XLI|Defense bill FY2026 (Senate)
HR8800-119|+|LMT NOC GD HII|XLI|Defense bill FY2027 (House)
S4784-119|+|LMT NOC GD HII|XLI|Defense bill FY2027 (Senate)
HR11244-119|+|LMT NOC GD HII|XLI|Defense bill FY2027 (compromise)
HR7776-117|+|LMT NOC GD HII|XLI|Defense bill FY2023
S1605-117|+|LMT NOC GD HII|XLI|Defense bill FY2022
HR6395-116|+|LMT NOC GD HII|XLI|Defense bill FY2021
S1790-116|+|LMT NOC GD HII|XLI|Defense bill FY2020
HR5515-115|+|LMT NOC GD HII|XLI|Defense bill FY2019
SJRES36-116|-|RTX LMT|XLI|Block Saudi arms sale
SJRES111-118|-|RTX BA GD|XLI|Block Israel arms sale
# --- tax, labor, food, education, guns, retail
HR1-115|+|T VZ CSX LUV KR|SPY|2017 tax cuts (high-tax payers)
HR1-115|-|TOL PHM LEN|XLY|2017 tax cuts (homebuilders)
HR7024-118|+|LMT META INTC F|SPY|R&D and depreciation tax bill
HR5377-116|+|TOL|XLY|Raise SALT cap
S743-113|+|WMT TGT BBY|XLY|Internet sales tax
S743-113|-|AMZN EBAY|XLY|Internet sales tax (online)
HR582-116|-|MCD DRI WMT DG|XLY|$15 minimum wage
HR842-117|-|UBER LYFT DASH AMZN|XLY|PRO Act union bill
HR2474-116|-|UBER LYFT AMZN|XLY|PRO Act union bill (2020)
HJRES98-118|+|MCD YUM MAN|XLY|Overturn joint employer rule
SJRES29-117|+|KFY MAN WMT|XLI|Overturn vaccine-or-test rule
HJRES45-118|-|SOFI NAVI NNI|XLF|Overturn student debt relief
HJRES45-118|+|SOFI|XLF|Overturn student debt relief (refinancer)
HJRES76-116|-|LOPE STRA PRDO|IWM|Overturn borrower defense rule
SJRES196-119|0|SOFI NAVI NNI|XLF|Overturn student loan rule
HR1599-114|+|GIS KHC CAG ADM|XLP|Block state GMO labels
S764-114|+|GIS KHC CAG ADM|XLP|GMO labeling law
HR2393-114|+|TSN PPC HRL|XLP|Repeal meat origin labels
SJRES62-118|+|TSN|XLP|Block Paraguay beef
HR7606-117|-|TSN PPC|XLP|Meatpacker investigator
HR1147-118|+|BRBR LWAY|XLP|Whole milk in schools
HR2-115|+|DE ADM CTVA|XLI|Farm bill 2018
HR11270-119|+|DE ADM CTVA|XLI|Farm bill 2026
HR7567-119|+|DE ADM CTVA|XLI|Farm bill 2026 (House first pass)
HR2642-113|+|DE ADM|XLI|Farm bill 2014
HR8-117|-|RGR SWBI|XLY|Background checks (2021)
HR8-116|-|RGR SWBI|XLY|Background checks (2019)
HR1808-117|-|RGR SWBI|XLY|Assault weapons ban
S2938-117|-|RGR SWBI|XLY|Bipartisan gun safety law
HJRES44-118|+|SWBI RGR|XLY|Overturn pistol brace rule
HR38-115|+|RGR SWBI AXON|XLY|Concealed carry reciprocity
HR2-118|+|GEO CXW|IWM|Secure the Border Act
S5-119|+|GEO CXW|IWM|Laken Riley detention act
HR29-119|+|GEO CXW|IWM|Laken Riley detention act (House)
HR1-119|+|GEO CXW|IWM|2025 tax bill (detention money)
HR1-119|+|PLTR LMT RTX NOC|XLI|2025 tax bill (defense money)
S756-115|-|GEO CXW|IWM|First Step prison reform
"""
# Second pass (2026-12-28): every remaining roll-call bill, amendment vote and confirmation, read one by one from title, official summary
# or amendment text, before any price was looked at. Keys like H113.1.281 / S113.134 / N117.157: see build_amend_nominations.py
M2 = """
# --- crypto and payments
HR6572-118|+|COIN MSTR|IWM|Blockchain promotion bill
S119.343|-|COIN|IWM|Crypto conflict-of-interest amendment to 2025 tax bill
N117.157|-|COIN MSTR|IWM|Gensler to lead SEC (tougher on crypto)
N119.205|+|COIN HOOD|IWM|Atkins to lead SEC (friendlier to crypto)
H117.2.273|-|V MA XYZ|XLF|Right to pay in cash at shops
# --- banks, lenders, insurers, exchanges
HR83-113|+|C JPM BAC GS MS|XLF|2014 spending deal carrying the swaps push-out repeal
HR1256-113|+|JPM C BAC GS MS|XLF|Exempt cross-border swaps from US rules
HR4413-113|+|CME ICE|XLF|CFTC rule relief (2014)
HR2289-114|+|CME ICE|XLF|CFTC rule relief (2015)
HR238-115|+|CME ICE|XLF|CFTC rule relief (2017)
HR5749-115|+|VIRT CBOE|XLF|Lower capital charge for options market makers
HR3193-113|+|COF WFC|XLF|Weaken the CFPB (2014)
HR1500-116|-|COF SYF WRLD|XLF|Strengthen the CFPB (2019)
HR766-114|+|WRLD EZPW FCFS|IWM|End Operation Choke Point (payday and pawn lenders)
HR2706-115|+|WRLD EZPW FCFS|IWM|End Operation Choke Point (2017)
HR3299-115|+|ENVA|IWM|Keep bank interest rates valid after loans are sold
HR3192-114|+|FAF FNF|XLF|Grace period on mortgage closing rules (title insurers)
HR3978-115|+|FAF FNF|XLF|Title insurance disclosure fix
HR685-114|+|FAF FNF|XLF|Affiliated title fees left out of mortgage cost cap (2015)
HR1153-115|+|FAF FNF|XLF|Affiliated title fees left out of mortgage cost cap (2018)
HR1210-114|+|WFC PNC USB|XLF|Safe harbour for mortgages banks keep
HR3340-114|+|MET PRU AIG|XLF|Rein in too-big-to-fail council (big insurers)
HR4061-115|+|MET PRU AIG|XLF|Rein in too-big-to-fail council (2018)
HR5143-114|+|MET PRU|XLF|Shield insurers from global capital rules
HR4292-115|+|C BAC GS|XLF|Less frequent living wills
HR1116-115|+|ZION KEY RF|XLF|Tailor bank rules to size
HR4545-115|+|ZION KEY RF|XLF|Appeals for bank exams
HR4616-117|+|CME|XLF|Move old loans from LIBOR to SOFR (CME futures)
HR1187-117|+|MSCI|XLF|Mandatory ESG disclosure (data seller)
HR2799-118|+|KKR APO BX|XLF|Open private funds to more investors (2024)
HR3383-119|+|KKR APO BX|XLF|Open private funds to more investors (2025)
HR3394-119|+|KKR APO BX|XLF|Wider accredited investor test
HR1013-119|+|BLK TROW|XLF|Let 403(b) plans use collective trusts
HR3564-118|+|MTG ESNT RDN|XLF|Undo mortgage fee change (mortgage insurers)
HR3911-115|+|MCO SPGI|XLF|Lighter exams for rating agencies
HR5003-116|-|ECPG PRAA|IWM|Limits on collecting from servicemembers
HR1155-113|+|AJG BRO|XLF|One licence for insurance brokers
HR982-113|+|OI HIG|XLB|Asbestos claims disclosure (2013)
HR1927-114|+|OI HIG|XLB|Class action and asbestos limits (2016)
HR985-115|+|OI HIG|XLB|Class action and asbestos limits (2017)
HR1423-116|-|COF SYF|XLF|Ban forced arbitration (2019)
HR963-117|-|COF SYF|XLF|Ban forced arbitration (2022)
HR2954-117|+|BLK TROW PFG VOYA|XLF|SECURE 2.0 retirement saving
HR2617-117|+|BLK TROW PFG VOYA|XLF|2022 omnibus carrying SECURE 2.0
HJRES30-118|-|BLK|XLF|Overturn ESG rule for pension funds
HR1799-117|+|LOB NEWT|IWM|Extend small-business PPP loans
HR2987-119|+|LOB NEWT|IWM|Cap new small-business lenders (existing licence holders)
HJRES90-116|-|BAC JPM WFC|XLF|Overturn lending rule for poor areas
S2328-114|0|MBI AGO|XLF|Puerto Rico debt restructuring (bond insurers)
HR5278-114|0|MBI AGO|XLF|Puerto Rico debt restructuring, House (bond insurers)
HR1105-114|-|LNC PFG|XLF|Repeal estate tax (less estate insurance)
SJRES95-119|-|KKR APO BX|XLF|Undo minimum-tax relief for partnerships
S2432-113|-|SLM NAVI|XLF|Refinance student loans with the government
HJRES88-118|+|NAVI SOFI|XLF|Overturn cheap student loan repayment plan
SJRES43-118|+|NAVI SOFI|XLF|Overturn cheap student loan repayment plan (Senate)
HR3746-118|+|SOFI NAVI|XLF|2023 debt ceiling deal (ends student loan pause)
S113.70|-|JPM BAC C|XLF|End too-big-to-fail advantage
S119.562|-|JPM BAC WFC|XLF|Stop the Fed paying banks interest on reserves
H114.2.381|+|MET PRU|XLF|Block too-big-to-fail labels on nonbanks
H114.2.360|+|COF SYF|XLF|Limit CFPB arbitration rule
H116.1.226|-|COF SYF|XLF|Bring back CFPB arbitration ban
H114.2.369|-|WRLD ENVA|IWM|Let the CFPB write payday loan rules
H117.1.269|-|SLM NAVI|XLF|Discharge private student loans on death
H117.1.271|-|ECPG PRAA|IWM|Limits on military medical debt collection
H116.2.149|-|SLM NAVI|XLF|$10,000 off private student loans
H118.1.626|+|COF SYF ENVA|XLF|Cut the CFPB budget
N113.174|-|COF WRLD|XLF|Cordray to lead CFPB
N115.580|+|COF WRLD ENVA|XLF|Kraninger to lead CFPB
N117.399|-|COF SYF ENVA|XLF|Chopra to lead CFPB
N115.118|+|GS MS|XLF|Clayton to lead SEC
N115.213|+|JPM C GS|XLF|Quarles to the Fed
N115.277|+|JPM WFC ZION|XLF|Otting to lead bank regulator OCC
N115.434|+|ZION KEY RF|XLF|McWilliams to lead FDIC
N117.778|-|JPM C BAC GS|XLF|Barr as Fed bank supervisor
N119.291|+|JPM C BAC GS|XLF|Bowman as Fed bank supervisor
N119.383|+|JPM WFC ZION|XLF|Gould to lead bank regulator OCC
N113.252|0|FNMA FMCC|XLF|Watt to lead housing finance agency
N116.64|+|FNMA FMCC|XLF|Calabria to lead housing finance agency
N119.121|+|FNMA FMCC|XLF|Pulte to lead housing finance agency
# --- cannabis, tobacco, hemp
HR5371-119|-|TLRY|IWM|Shutdown deal that bans most hemp THC
S119.614|+|TLRY|IWM|Strike the hemp ban from the shutdown deal
HR8454-117|+|TLRY CGC CRON|IWM|Easier marijuana research
S326-118|+|TLRY CGC CRON|IWM|VA medical cannabis research
HR4368-118|+|MO BTI|XLP|Farm spending bill blocking the menthol ban
HR1865-116|-|MO|XLP|2019 spending deal raising tobacco age to 21
H113.2.258|+|SMG|XLB|Protect state medical marijuana (grow supplies)
H114.1.283|+|SMG|XLB|Protect state medical marijuana (2015)
H114.1.285|+|SMG|XLB|Protect state legal marijuana (2015)
H116.1.370|+|TLRY CGC CRON SMG|IWM|Stop DOJ acting on state-legal cannabis (2019)
H116.2.174|+|TLRY CGC CRON SMG|IWM|Stop DOJ acting on state-legal cannabis (2020)
H117.1.230|+|CMPS ATAI|XBI|Allow research on psychedelics
N115.59|-|SMG|XLB|Sessions as attorney general (cannabis)
# --- health
S622-113|+|ZTS IDXX|XLV|Animal drug approvals
HR4015-113|-|HCA CYH|XLV|Medicare doctor pay fix that delays the insurance mandate
HR3204-113|+|MCK COR|XLV|Drug tracking and compounding law (distributors)
HR3350-113|0|UNH HUM|XLV|Let people keep old health plans
HR2575-113|+|DRI CAKE TXRH|XLY|40-hour work week for health mandate (2014)
HR30-114|+|DRI CAKE TXRH|XLY|40-hour work week for health mandate (2015)
HR1190-114|+|HCA UHS|XLV|Repeal Medicare cost board (2015)
HR849-115|+|HCA UHS|XLV|Repeal Medicare cost board (2017)
HR5659-114|+|DVA|XLV|Let kidney patients join Medicare Advantage
HR5659-114|-|HUM|XLV|Let kidney patients join Medicare Advantage (insurer)
HR1892-115|-|PFE MRK LLY BMY|XLV|2018 budget deal (drugmakers pay more in Medicare)
HR1892-115|+|PLUG FCEL|XLI|2018 budget deal (fuel cell credit back)
HR195-115|+|BSX SYK EW|XLV|January 2018 funding deal delaying device tax
HR1865-116|+|MDT BSX SYK|XLV|2019 spending deal ending device tax
HR1865-116|+|UNH HUM CVS|XLV|2019 spending deal ending insurer tax
S113.47|+|MDT BSX SYK|XLV|Senate test vote to end device tax
HR1101-115|-|CNC MOH|XLV|Association health plans
HR6311-115|+|HQY|XLV|Bigger health savings accounts
HR6199-115|+|HQY|XLV|Health savings accounts cover more
HR1270-114|+|HQY|XLV|Health savings accounts cover more (2016)
HR307-113|+|EBS SIGA|XBI|Pandemic stockpile law (2013)
HR7328-115|+|EBS SIGA|XBI|Pandemic stockpile renewal (2018)
HR269-116|+|EBS SIGA|XBI|Pandemic stockpile renewal (2019)
HR3635-117|+|EBS SIGA|XBI|Stronger national stockpile
HR5243-114|+|INO|XBI|Zika funding (House)
HR2577-114|+|INO|XBI|Zika funding (Senate and final fights)
HR1215-115|+|PRA|XLF|Cap medical malpractice awards (insurer)
HR1304-115|+|VOYA|XLF|Protect stop-loss insurance for self-insured employers
HR2115-116|-|CVS CI|XLV|Publish PBM drug discounts
S2554-115|-|CVS CI|XLV|End pharmacist gag clauses
HR10545-118|+|CVS CI UNH|XLV|December 2024 funding deal that dropped PBM limits
HR7148-119|-|CVS CI UNH|XLV|2026 spending law carrying PBM limits
HR1916-117|+|ALGN|XLV|Insurance must cover dental birth defects
HR3630-117|+|TCMD|IWM|Medicare covers lymphedema garments
HR7666-117|+|ACHC UHS|XLV|Mental health funding
HR4531-118|+|ACHC UHS|XLV|Opioid treatment renewal (2023)
HR2483-119|+|ACHC UHS|XLV|Opioid treatment renewal (2025)
HR8373-117|+|OGN|XLV|Right to contraception (House)
S4381-118|+|OGN|XLV|Right to contraception (Senate)
S4445-118|+|PGNY|XLV|Right to IVF
S119.82|+|PGNY|XLV|Protect IVF access, budget vote
HR485-118|+|PFE LLY MRK|XLV|Ban quality-of-life drug pricing tests
HR6201-116|+|DGX LH|XLV|Free COVID testing law
HR925-116|+|THC CYH|XLV|Heroes Act hospital aid
HR6800-116|+|THC CYH|XLV|Heroes Act hospital aid (first pass)
S610-117|+|HCA THC CYH UHS|XLV|Postpone Medicare payment cuts (Dec 2021)
HR1868-117|+|HCA THC CYH UHS|XLV|Postpone Medicare payment cuts (spring 2021)
HR1195-117|-|HCA UHS|XLV|Hospital violence rules (2021)
HR1309-116|-|HCA UHS|XLV|Hospital violence rules (2019)
S2372-115|+|UNH|XLV|VA private care law (Optum network)
HR3967-117|+|MMS LDOS|XLI|Burn-pit benefits (disability exam contractors), House
S3373-117|+|MMS LDOS|XLI|Burn-pit benefits (disability exam contractors), Senate
HR542-118|+|ADUS|IWM|VA home care expansion
HR8371-118|+|ADUS|IWM|VA home care expansion (package)
S141-118|+|ADUS|IWM|VA home care expansion (final)
HR2471-117|+|TDOC|XLV|2022 omnibus extending telehealth
S115.20|-|PFE MRK LLY|XLV|Import drugs from Canada, budget vote
S117.820|+|XRAY HSIC|XLV|Dental cover in Medicare
S117.826|+|PFE MRK LLY|XLV|Soften drug price rules in IRA
S117.838|+|CNC MOH HCA|XLV|Medicaid cover in holdout states
S117.841|-|LLY NVO|XLV|Insulin discount vote in IRA
S119.80|+|CNC MOH OSCR|XLV|Extend ACA credits, budget vote
S119.339|+|CNC MOH OSCR|XLV|Extend ACA credits, tax bill vote
S119.342|-|CNC MOH HCA THC|XLV|Cut federal share of Medicaid expansion
S119.361|+|HCA THC CYH|XLV|Strike limits on Medicaid hospital payments
S119.362|-|PFE MRK LLY|XLV|Halve Medicare drug prices
S119.760|-|PFE MRK LLY|XLV|Halve US drug prices, budget vote
N114.364|+|PFE MRK BMY|XLV|Califf to lead FDA (2016)
N115.61|-|HCA THC MOH|XLV|Price to lead health department (ACA opponent)
N115.86|-|HCA THC MOH|XLV|Verma to lead Medicare and Medicaid
N115.124|+|PFE MRK BMY|XLV|Gottlieb to lead FDA
N115.346|+|LLY PFE MRK|XLV|Azar, ex-Lilly, to lead health department
N117.125|-|PFE MRK LLY|XLV|Becerra to lead health department
N117.201|+|CNC MOH|XLV|Brooks-LaSure to lead Medicare and Medicaid
N119.52|-|MRNA PFE NVAX|XLV|Kennedy to lead health department (vaccines)
N119.143|-|MRNA NVAX|XLV|Makary to lead FDA
N119.167|+|UNH HUM CVS|XLV|Oz to lead Medicare and Medicaid
# --- airlines, travel, rail, trucks, autos
HR1765-113|+|DAL UAL LUV|IYT|End air controller furloughs
HR5462-113|+|DAL UAL LUV|IYT|Cap airport security fee
HR636-114|+|DAL UAL LUV|IYT|2016 aviation law
HR133-116|+|DAL UAL AAL|IYT|December 2020 relief (airline payroll aid)
HR5371-119|+|DAL UAL AAL|IYT|End the 2025 shutdown (flight cuts)
SJRES37-117|+|DAL UAL AAL CCL|IYT|End travel mask mandate
HR4450-113|+|MAR HLT|XLY|Tourism promotion
HR6543-118|-|ABNB BKNG EXPE MAR HLT|XLY|Show hotel fees upfront
HR1848-113|+|TXT|XLI|Faster small plane certification
HR7321-117|+|AIR|XLI|Tighter rules on foreign repair shops
S516-117|+|JOBY ACHR|IWM|Air taxi plan (Senate bill)
HR1339-117|+|JOBY ACHR|IWM|Air taxi plan (House bill)
S2503-119|+|GRMN HON|XLI|Aircraft tracking mandate (Senate bill)
HR7613-119|+|GRMN HON|XLI|Aircraft tracking mandate (House bill)
HR3095-113|-|RMD|XLV|Slow trucker sleep apnoea testing
HR2719-113|+|OSIS|XLI|Airport scanner buying plan
HJRES100-117|+|UNP CSX NSC|IYT|Block the 2022 rail strike
HR397-116|+|UPS ARCB|IYT|Rescue union pension funds
HR3076-117|-|UPS FDX|IYT|Postal reform (stronger rival)
HR2382-116|-|UPS FDX|IYT|Postal health prefunding repeal
HR8015-116|-|UPS FDX|IYT|Postal funding 2020
HR1836-118|-|ZIM|IYT|Ocean shipping rules 2024
HR2035-119|+|MATX|IYT|US cargo on US ships
HR7084-119|+|VMC|XLB|Punish seizure of US property abroad (Vulcan's Mexican port)
HR973-119|-|NIU|XLY|E-bike battery rules (scooter maker)
HR973-119|+|ULS|XLI|E-bike battery rules (safety testing)
HR1797-118|-|NIU|XLY|E-bike battery rules (2024)
HJRES210-119|+|MATX CCL|IYT|Overturn California port emissions rule
S114.382|-|DAL UAL AAL|IYT|Minimum airline seat size
H114.1.588|-|UNP CSX NSC|IYT|Heavier trucks on interstates (rail loses freight)
H114.1.601|+|JBHT KNX CHRW|IYT|One national trucking standard
H115.2.159|+|JBHT KNX CHRW|IYT|Pre-empt state trucker break rules
H115.2.163|+|CHRW LSTR|IYT|National hiring standard for freight brokers
H114.1.312|-|GBX TRN|XLI|Block safer oil tank car rule (car builders)
H117.2.24|-|ZIM MATX|IYT|Ocean shipping rules added to chips bill
H118.1.360|-|JOBY ACHR|IWM|Cut air taxi ports from airport funds
H118.1.614|-|CHPT EVGO BLNK|IWM|Defund EV charger program
H118.1.587|-|BLBD|XLI|Defund clean school buses
H118.1.615|+|JBLU|IYT|Stop DOT reviewing airline mergers
H118.1.616|-|ALV MBLY|XLY|Defund drunk-driving detection in cars
H119.2.43|-|ALV MBLY|XLY|Defund drunk-driving detection in cars (2026)
# --- energy
HR1900-113|+|KMI WMB TRP|XLE|Faster gas pipeline permits (2013)
HR161-114|+|KMI WMB TRP|XLE|Faster gas pipeline permits (2015)
HR2910-115|+|KMI WMB TRP|XLE|Faster gas pipeline permits (2017)
HR3301-113|+|ENB TRP|XLE|Easier cross-border pipelines (2014)
HR2883-115|+|ENB TRP|XLE|Easier cross-border pipelines (2017)
HR3062-119|+|ENB TRP|XLE|Easier cross-border pipelines (2025)
HR2728-113|+|RRC EQT AR|XLE|Leave fracking rules to states
HR1965-113|+|DVN OXY|XLE|Faster drilling on federal land
HR2231-113|+|RIG NE|XLE|More offshore leasing
HR1613-113|+|RIG NE|XLE|US-Mexico Gulf drilling deal
HR4899-113|+|RIG DVN|XLE|More federal oil leasing
HR2-113|+|RIG DVN KMI|XLE|Energy package 2014
HR8-114|+|KMI LNG|XLE|Energy package 2015 (House)
S2012-114|+|KMI LNG|XLE|Energy package 2016 (Senate)
S2262-113|+|JCI AOS|XLI|Building efficiency bill 2014
HR527-113|+|APD|XLB|Keep federal helium flowing
HR3053-115|+|EXC ETR|XLU|Restart Yucca nuclear waste site
HR4447-116|+|FSLR PLUG|XLI|Clean energy package 2020
HR7409-118|+|ORA|XLU|Easier geothermal permits (2024)
HR5587-119|+|ORA|XLU|Easier geothermal permits (2025)
HR1449-118|+|ORA|XLU|Yearly geothermal lease sales
HR1615-118|+|ATO OGS WHR|XLU|Block gas stove ban
HR1640-118|+|ATO OGS WHR|XLU|Block gas stove efficiency rule
HR7700-118|+|WHR|XLY|Block dishwasher rule
HR7637-118|+|WHR|XLY|Block refrigerator rule
HR7673-118|+|WHR|XLY|Block washer rule
HJRES42-119|+|WHR|XLY|Overturn appliance labelling rule
HR4593-119|+|MAS FBIN|XLY|Undo showerhead limits
HJRES24-119|+|LII CARR|XLI|Overturn walk-in cooler rule
HR4758-119|-|CARR TT|XLI|End home electrification rebates
HR1047-119|+|VST NRG CEG|XLU|Put gas and nuclear plants first in the grid queue
HR3628-119|+|VST NRG CEG|XLU|States must plan for always-on power
HR11115-119|-|GPRE REX ADM|XLE|End the ethanol mandate (ethanol makers)
HR11115-119|+|VLO PBF DINO|XLE|End the ethanol mandate (refiners)
HR3015-119|+|BTU|XLE|Bring back the coal council
HR4690-119|+|ATO OGS|XLU|Allow gas in federal buildings
HR2347-119|+|WMB KMI|XLE|Faster permits package 2026
HR3826-113|+|BTU AEP|XLU|Block carbon rule for power plants (2014)
HR2218-113|+|AEP DUK SO|XLU|State control of coal ash (2013)
HR1734-114|+|AEP DUK SO|XLU|State control of coal ash (2015)
HR1644-114|+|BTU ARLP|XLE|Slow stream rule for mines
HR2824-113|+|BTU ARLP|XLE|Block stream rule for mines
SJRES188-119|-|AEP SO BTU|XLU|Restore power plant mercury limits
SJRES60-119|-|AEP|XLU|Undo Indiana smog allowance rule
SJRES76-119|-|DVN OXY|XLE|Undo delay of oil methane rule
SJRES89-119|+|BTU|XLE|Reopen Wyoming coal leasing
HJRES105-119|+|CHRD|XLE|Undo North Dakota drilling limits
HR205-116|-|RIG|XLE|Ban drilling off Florida
HR1373-116|-|UUUU|XLB|Ban uranium mining near Grand Canyon
SJRES11-119|+|RIG TALO|XLE|Undo offshore archaeology rule
SJRES9-118|+|DVN FANG|XLE|Undo prairie chicken protection (drilling land)
HR3746-118|+|EQT|XLE|2023 debt ceiling deal (approves Mountain Valley Pipeline)
HR133-116|+|ENPH RUN SEDG|XLK|December 2020 relief (longer solar credit)
S3436-117|+|LNG|XLE|Nord Stream 2 sanctions
HR1616-116|+|LNG|XLE|Help Europe replace Russian gas
SJRES221-119|-|CCJ BWXT|XLI|Block nuclear deal with Saudi Arabia
HR5711-114|-|BA|XLI|Block financing for sales to Iran (Boeing jets)
S113.61|+|TRP|XLE|Keystone XL test vote 2013
S117.32|+|TRP|XLE|Keystone XL test vote 2021
S117.83|+|TRP|XLE|Keystone XL vote in relief bill
S114.33|+|FSLR|XLE|Solar rebate vote
S114.44|+|FSLR NEE|XLE|Renewable power standard vote
S114.34|+|LNG|XLE|LNG export vote on Keystone bill
H114.1.664|+|COP OXY|XLE|Crude exports added to energy bill
H113.1.335|-|LEU|XLE|Cut uranium enrichment money (USEC)
H113.1.336|-|LEU|XLE|Strike uranium enrichment money (USEC)
S118.202|+|LEU CCJ|XLE|Nuclear fuel program in defense bill
S118.145|-|EQT|XLE|Strike Mountain Valley Pipeline approval
H114.2.421|-|BTU|XLE|Allow the stream rule
H114.2.422|+|DVN OXY|XLE|Block methane waste rule
H114.2.444|+|RIG|XLE|Block offshore well rule
H114.2.461|+|RIG|XLE|Keep Arctic oil sales
H115.2.346|+|DVN OXY|XLE|Block EPA methane rule
H116.1.378|-|RIG|XLE|Block offshore leasing work (2019)
H116.1.379|-|RIG|XLE|Block Atlantic drilling (2019)
H116.1.385|+|DVN OXY|XLE|Block methane rule (2019)
H116.1.381|+|BTU AEP|XLU|Block carbon rules (2019)
H116.1.395|-|BTU AEP|XLU|Protect mercury limits (2019)
H116.1.399|-|NFE|XLE|Ban LNG by rail
H117.2.229|-|VLO MPC|XLE|Gasoline price probe
H118.1.171|+|ATO OGS WHR|XLU|Block gas stove rule in energy bill
H118.1.172|+|EQT AR|XLE|Undo river basin fracking bans (2023)
H118.2.364|+|EQT AR|XLE|Undo Delaware basin fracking ban (2024)
H119.1.227|+|EQT AR|XLE|Undo Delaware basin fracking ban (2025)
H118.1.593|+|COP DVN|XLE|Undo higher federal oil royalties
H118.1.533|-|PLUG|XLI|Defund clean energy office
H118.1.534|-|PLUG|XLI|Defund clean energy demonstrations
H118.2.384|-|RUN|XLK|Defund green bank (rooftop solar)
H119.1.250|-|D ES|XLU|Hurdle for offshore wind
S117.817|+|COP DVN|XLE|Strike oil tax from IRA
S117.819|+|DVN OXY|XLE|Force onshore lease sales in IRA
S117.831|+|RIG|XLE|Force offshore lease sales in IRA
S117.834|+|BTU ARLP|XLE|Approve coal leases in IRA
S119.360|-|FSLR RUN ENPH NEE|XLK|End wind and solar credits sooner
S119.364|+|FSLR NEE|XLK|Keep wind and solar credits
S119.365|+|RUN ENPH SEDG|XLK|Keep home solar credit
S119.366|+|FSLR RUN ENPH|XLK|Keep clean energy credits
N113.180|-|BTU AEP|XLU|McCarthy to lead EPA
N115.71|+|BTU AEP|XLU|Pruitt to lead EPA
N115.75|+|BTU DVN|XLE|Zinke to lead Interior
N115.79|+|LNG|XLE|Perry to lead Energy
N115.268|+|AEP BTU|XLU|Wehrum to run EPA air office
N116.33|+|BTU AEP|XLU|Wheeler to lead EPA
N116.77|+|RIG DVN|XLE|Bernhardt to lead Interior
N117.66|+|PLUG FSLR CHPT|XLK|Granholm to lead Energy
N117.116|-|BTU AEP|XLU|Regan to lead EPA
N117.119|-|DVN RIG OXY|XLE|Haaland to lead Interior
N118.382|-|AEP SO|XLU|Goffman to run EPA air office
N119.24|+|BTU AEP|XLU|Zeldin to lead EPA
N119.26|+|RIG DVN|XLE|Burgum to lead Interior
N119.30|+|LNG LBRT|XLE|Wright, Liberty Energy founder, to lead Energy
N119.620|+|OKLO SMR|XLU|Nieh to nuclear regulator
N119.652|+|OKLO SMR|XLU|Weaver to nuclear regulator
# --- infrastructure, housing, water
HR761-113|+|FCX NEM|XLB|Faster mine permits (2013)
HR1937-114|+|FCX NEM|XLB|Faster mine permits (2015)
HR1501-119|+|FCX MP|XLB|Faster mine permits (2025)
HR3617-119|+|MP USAR|XLB|Secure critical minerals supply
HR3905-115|+|ANFGF|XLB|Reopen Minnesota copper lands (2017)
HR3195-118|+|ANFGF|XLB|Reopen Minnesota copper lands (2024)
HJRES106-119|+|TMQ|XLB|Undo Alaska land plan (Ambler copper road)
H116.1.363|-|NAK|XLB|Block the Pebble Mine review
HR1526-113|+|LPX|XLB|More federal timber (2013)
HR2936-115|+|LPX|XLB|More federal timber (2017)
HR2647-114|+|LPX|XLB|More federal timber (2015)
HR8790-118|+|LPX PCG EIX|XLU|Fix Our Forests (2024)
HR471-119|+|LPX PCG EIX|XLU|Fix Our Forests (2025)
HR1873-115|+|PCG EIX|XLU|Clear trees near power lines
HR5078-113|+|PHM DHI|XHB|Block wider water rule (2014)
HR1732-114|+|PHM DHI|XHB|Block wider water rule (2015)
SJRES22-114|+|PHM DHI|XHB|Overturn water rule (2015)
HJRES27-118|+|PHM DHI|XHB|Overturn water rule (2023)
HR7023-118|+|PHM DHI|XHB|Clean water permits relief
SJRES204-119|-|WY DHI|XHB|Restore wide endangered species harm rule
HR3370-113|+|LEN PHM|XHB|Undo flood insurance price rises
S1926-113|+|LEN PHM|XHB|Delay flood insurance price rises
HR7301-116|+|INVH AVB EQR||Rent and mortgage aid 2020
S119.64|-|INVH AMH||Limit hedge fund house buying, 2025 budget vote
S119.759|-|INVH AMH||Limit hedge fund house buying, 2026 budget vote
S119.801|+|PHM DHI|XHB|Build 7 million homes vote
HR5184-119|+|CVCO SKY|XHB|End efficiency rule for manufactured homes
HR2353-114|+|VMC MLM|XLB|Highway money patch (May 2015)
HR3038-114|+|VMC MLM|XLB|Highway money patch (July 2015)
HR3236-114|+|VMC MLM|XLB|Highway money patch (final July 2015)
HR5434-117|+|VMC MLM|XLB|Highway money patch (Oct 2021)
S914-117|+|XYL MWA|XLI|Water pipes and sewers money
S601-113|+|GLDD|IWM|Ports and dredging bill 2013
S2848-114|+|GLDD|IWM|Ports and dredging bill 2016 (Senate)
HR5303-114|+|GLDD|IWM|Ports and dredging bill 2016 (House)
S612-114|+|GLDD|IWM|Ports and dredging law 2016
HR8-115|+|GLDD|IWM|Ports and dredging bill 2018
HR8812-118|+|GLDD|IWM|Ports and dredging bill 2024
S4367-118|+|GLDD|IWM|Ports and dredging law 2024
HR2440-116|+|GLDD|IWM|Spend the harbor fund
HR2898-114|+|CDZI LMNR|IWM|California farm water (2015)
HR23-115|+|CDZI LMNR|IWM|California farm water (2017)
HR3964-113|+|CDZI LMNR|IWM|California farm water (2014)
HR2576-114|+|OLN EMN HUN|XLB|One national chemical safety law
HR4775-114|+|LYB HUN|XLB|Delay smog limits (2016)
HR806-115|+|LYB HUN|XLB|Delay smog limits (2017)
HR935-113|+|FMC|XLB|Fewer pesticide permits (2013)
HR897-114|+|FMC|XLB|Fewer pesticide permits (Zika)
HR953-115|+|FMC|XLB|Fewer pesticide permits (2017)
SJRES31-119|+|LYB OLN|XLB|Ease toxic air rule
SJRES187-119|-|MMM CC|XLB|Undo delay of PFAS reporting
H116.2.9|+|MMM CC|XLB|Strip Superfund listing from PFAS bill
S117.818|+|LYB OLN|XLB|Strike Superfund tax from IRA
H118.2.182|+|CLF ETN HUBB|XLI|Block transformer efficiency rule
H118.1.544|-|BWXT FLR|XLI|Defund plutonium pits in South Carolina
H118.2.375|-|PWR MTZ|XLI|Block FERC transmission planning rule
# --- chips, tech, telecom, media, space
HR3309-113|-|IDCC RMBS|XLK|Patent troll bill (patent licensors)
HR7520-118|-|RAMP TRU EFX|XLK|Data broker limits (China)
HR4639-118|-|TRI RELX|XLI|Stop police buying personal data
HR624-113|+|PANW FTNT|XLK|Cyber threat sharing (CISPA)
HR1560-114|+|PANW FTNT|XLK|Cyber threat sharing (House, 2015)
HR1731-114|+|PANW FTNT|XLK|Cyber threat sharing (Homeland, 2015)
S754-114|+|PANW FTNT|XLK|Cyber threat sharing (Senate, 2015)
HR7535-117|+|IONQ|XLK|Prepare agencies for quantum computers
HR1123-113|-|T VZ|XLK|Let customers unlock phones
HR5525-114|-|AMX||End phone subsidies for the poor (TracFone)
S113.84|-|AMX||End phone subsidies vote (TracFone)
S151-116|-|TWLO BAND|XLK|Robocall law
HR3375-116|-|TWLO BAND|XLK|Robocall bill (House)
HR451-116|+|MSI|XLK|Let police keep radio spectrum
HR1338-118|+|IRDM GSAT ASTS|IWM|Faster satellite licences
HR1681-119|+|CCI AMT||Faster tower permits on federal land
S146-119|-|META SNAP|XLK|Take It Down Act
HR4412-113|+|BA LMT|XLI|NASA plan 2014
HR880-114|+|MSFT INTC QCOM|XLK|Permanent research credit (2015)
HR4438-113|+|MSFT INTC QCOM|XLK|Permanent research credit (2014)
S4668-119|0|FOXA DIS|XLK|College sports media rights pooling
HR33-119|+|TSM|XLK|End double tax with Taiwan
S116.562|+|INTC TXN MU|XLK|First chip factory incentives vote
S119.363|-|META GOOGL MSFT|XLK|Strike ban on state AI laws
H114.2.366|-|CMCSA CHTR T|XLK|Protect net neutrality funding
H114.2.372|+|CMCSA CHTR T|XLK|Block broadband privacy rule
N115.209|+|CMCSA CHTR T|XLK|Pai to FCC (against net neutrality)
N117.479|-|CMCSA CHTR T|XLK|Rosenworcel to FCC
N118.222|-|CMCSA CHTR T|XLK|Gomez to FCC (majority for net neutrality)
N119.317|+|SBGI NXST|IWM|Trusty to FCC (easier TV mergers)
N117.233|-|AMZN META GOOGL AAPL|XLK|Khan to FTC
N117.697|-|AMZN META GOOGL AAPL|XLK|Bedoya gives Khan a majority
N117.470|-|GOOGL AAPL|XLK|Kanter to run antitrust
N119.115|-|GOOGL AAPL|XLK|Slater to run antitrust
N119.123|-|NVDA AMAT LRCX|XLK|Kessler to run export controls
N119.650|+|RKLB LUNR|XLI|Isaacman to lead NASA
# --- trade, China, Russia
HR1295-114|+|PVH VFC|XLY|Africa and trade preference renewal
HR4979-115|+|TPR CPRI|XLY|Duty-free imports from poorer countries
HR644-114|+|NUE STLD|XLB|Tougher customs enforcement
HR1155-117|-|NKE CSIQ JKS|XLY|Xinjiang import ban (first House pass)
HR6270-116|-|NKE AAPL|XLY|Disclose Xinjiang suppliers
HR7108-117|+|AA CENX|XLB|End normal trade with Russia (US aluminium)
HR3364-115|-|XOM|XLE|Russia sanctions law 2017
S722-115|-|XOM|XLE|Russia sanctions (Senate) 2017
HR8351-117|-|ABT PRGO|XLV|Duty-free baby formula
HR7791-117|-|ABT|XLV|Let WIC buy rival formula
S114.187|+|F GM|XLY|Currency rules in trade deals (Detroit)
S114.206|+|BA GE CAT|XLI|Export-Import Bank test vote (June 2015)
S114.256|+|BA GE CAT|XLI|Export-Import Bank added to highway bill
H114.1.608|-|BA GE CAT|XLI|Limit Export-Import Bank
H114.1.610|-|BA GE|XLI|No Export-Import help for oil-fund countries (jets)
S118.140|-|AAPL NKE|XLY|Extra China duties in debt deal
N115.73|+|NUE STLD CLF|XLB|Ross to lead Commerce
N115.127|+|NUE STLD CLF|XLB|Lighthizer to lead trade
N119.57|+|NUE STLD CLF|XLB|Lutnick to lead Commerce
N119.94|-|NKE AAPL|XLY|Greer to lead trade (tariffs)
# --- defense
HR1960-113|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2014 (House)
S1197-113|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2014 (Senate)
HR3304-113|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2014 (final)
HR4435-113|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2015 (House)
HR3979-113|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2015 (final)
HR1735-114|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2016 (and veto)
S1356-114|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2016 (final)
HR4909-114|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2017 (House)
S2943-114|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2017 (final)
HR2810-115|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2018
HR2500-116|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2020 (House)
S4049-116|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2021 (Senate)
HR4350-117|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2022 (House)
HR7900-117|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2023 (House)
S2226-118|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2024 (Senate)
HR8070-118|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2025 (House)
HR3838-119|+|LMT NOC GD RTX HII|XLI|Defense policy bill 2026 (House)
HR2397-113|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2014
HR4870-113|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2015
HR2685-114|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2016
HR5293-114|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2017
HR3219-115|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2018
HR6157-115|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2019
HR2740-116|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2020
HR7617-116|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2021
HR4365-118|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2024
HR8774-118|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2025
HR4016-119|+|LMT NOC GD RTX HII|XLI|Defense spending bill 2026
HR3877-116|+|LMT NOC GD RTX|XLI|2019 budget deal lifting defense caps
HR1625-115|+|LMT NOC GD HII|XLI|2018 omnibus (defense jump)
HR6126-118|+|RTX LMT GD|XLI|Israel aid (Nov 2023)
HR7217-118|+|RTX LMT GD|XLI|Israel aid (Feb 2024)
HR8034-118|+|RTX LMT GD|XLI|Israel aid (Apr 2024)
HR8036-118|+|RTX LMT GD|XLI|Taiwan aid (Apr 2024)
HR5692-118|+|RTX LMT GD|XLI|Ukraine aid (Sept 2023)
HR5323-117|+|RTX|XLI|Iron Dome money
S3522-117|+|LMT RTX|XLI|Ukraine lend-lease
HR8369-118|+|BA RTX|XLI|Force weapons shipments to Israel
S114.484|-|GD|XLI|Block Saudi tank sale
S114.374|-|LMT RTX|XLI|Block Pakistan F-16 sale
SJRES42-115|-|RTX BA|XLI|Block Saudi guided bombs
SJRES65-115|-|LMT|XLI|Block Bahrain rocket launchers
SJRES26-116|-|BA|XLI|Block Qatar Apaches
SJRES20-116|-|RTX BA GD|XLI|Block Bahrain F-16 weapons
SJRES77-116|-|LMT RTX|XLI|Block UAE drones and munitions
SJRES78-116|-|LMT RTX|XLI|Block UAE F-35s
SJRES31-117|-|RTX|XLI|Block Saudi air-to-air missiles
SJRES35-117|-|LMT|XLI|Block Egypt transport planes
SJRES60-118|-|LMT|XLI|Block Turkey F-16s
SJRES113-118|-|GD|XLI|Block Israel mortar rounds
SJRES115-118|-|BA|XLI|Block Israel bomb kits
SJRES33-119|-|BA GD|XLI|Block Israel bombs (Apr 2025)
SJRES26-119|-|BA GD|XLI|Block Israel bombs (second Apr 2025 vote)
SJRES34-119|-|BA GD|XLI|Block Israel bomb kits (July 2025)
SJRES54-119|-|BA|XLI|Block UAE Chinooks
SJRES32-119|-|CAT|XLI|Block Israel bulldozers
SJRES138-119|-|GD BA|XLI|Block Israel 1,000 lb bombs
SJRES54-115|-|RTX LMT|XLI|End US role in Yemen (2018)
SJRES7-116|-|RTX LMT|XLI|End US role in Yemen (2019)
SJRES68-116|-|LMT RTX NOC|XLI|Limit war with Iran (2020)
S113.80|-|LMT|XLI|End MEADS missile defense
H113.1.222|-|HII|XLI|Cut a carrier (2013)
H114.1.228|-|HII|XLI|Cut a carrier (2015)
H113.1.230|-|RTX NOC|XLI|Cut missile defense
H114.1.203|-|RTX LMT|XLI|Cut new nuclear cruise missile
H115.1.364|-|RTX LMT|XLI|Hold back new nuclear cruise missile
H116.1.353|-|RTX LMT|XLI|Defund new nuclear cruise missile
H117.1.282|-|NOC|XLI|Defund new land-based missile (2021)
H117.2.321|-|NOC|XLI|Stop new land-based missile (2022)
H115.2.307|+|RTX|XLI|More AIM-120D missiles
H115.2.311|+|GD HII|XLI|More Virginia-class submarines
H116.1.347|+|LMT TXT|XLI|Future helicopter money
H117.2.319|-|LMT|XLI|Retire nine Littoral Combat Ships
H117.2.339|-|LMT|XLI|Limit F-16 sales to Turkey
H116.1.470|-|RTX|XLI|One-year ban on bombs for Saudi Arabia
H117.1.279|-|RTX BA|XLI|Stop servicing Saudi air force
S119.565|+|BA|XLI|No foreign jet for the president
HJRES59-113|+|BAH CACI SAIC LDOS|XLI|Keep government funded (Sept 2013; contractors)
HR2775-113|+|BAH CACI SAIC LDOS|XLI|Keep government funded (ends 2013 shutdown; contractors)
HJRES31-116|+|BAH CACI SAIC LDOS|XLI|Keep government funded (Feb 2019; contractors)
HR21-116|+|BAH CACI SAIC LDOS|XLI|Keep government funded (Jan 2019; contractors)
HR268-116|+|BAH CACI SAIC LDOS|XLI|Keep government funded (Jan 2019 votes; contractors)
HR5860-118|+|BAH CACI SAIC LDOS|XLI|Keep government funded (Sept 2023; contractors)
HR5525-118|+|BAH CACI SAIC LDOS|XLI|Keep government funded (Sept 2023 defeat; contractors)
HR10515-118|+|BAH CACI SAIC LDOS|XLI|Keep government funded (Dec 2024 defeat; contractors)
HR1968-119|+|BAH CACI SAIC LDOS|XLI|Keep government funded (Mar 2025; contractors)
S2882-119|+|BAH CACI SAIC LDOS|XLI|Keep government funded (Sept 2025 Democrats; contractors)
HR5371-119|+|BAH CACI SAIC LDOS|XLI|Keep government funded (2025 shutdown; contractors)
HR7147-119|+|BAH CACI SAIC LDOS|XLI|Keep government funded (2026 Homeland lapse; contractors)
# --- tax, labor, food, education, guns, retail
S954-113|+|DE ADM|XLI|Farm bill 2013 (Senate)
HR1947-113|+|DE ADM|XLI|Farm bill 2013 (House defeat)
HR3102-113|-|WMT DG KR|XLP|Cut food stamps (2013)
S2089-117|+|SYY USFD|XLP|Keep Kids Fed school meals
HR5609-117|-|TSN|XLP|Cattle contract library
HR5290-117|-|TSN|XLP|Livestock price reporting
HR2964-118|-|KMB PG|XLP|Label wipes do not flush
HR2017-114|+|DPZ PZZA|XLY|Ease menu calorie rule (2016)
HR772-115|+|DPZ PZZA|XLY|Ease menu calorie rule (2018)
S113.134|+|HSY MDLZ|XLP|Sugar reform vote (Senate 2013)
H113.1.281|+|HSY MDLZ|XLP|Sugar reform vote (House 2013)
H115.2.193|+|HSY MDLZ|XLP|Sugar reform vote (House 2018)
S113.135|-|GIS CAG|XLP|State GMO labels vote
H114.1.459|-|GIS CAG|XLP|GMO label amendment
H115.2.195|-|WMT DG KR|XLP|Stricter food stamp work rules
H119.2.145|+|COST KR|XLP|Food stamps for rotisserie chicken
H119.2.151|-|KO PEP|XLP|No food stamps for soda
H119.2.148|-|BAYRY||Strike pesticide label shield (Bayer)
H119.2.152|+|DE AGCO|XLI|Drop farm engine emission rules
S2223-113|-|MCD DRI WMT|XLY|$10.10 minimum wage
S117.74|-|MCD DRI WMT|XLY|$15 minimum wage vote in relief bill
HR3441-115|+|MCD YUM WEN|XLY|Narrow joint employer rule (2017)
HR5267-119|+|MCD YUM WEN|XLY|American Franchise Act
SJRES8-114|+|MCD WMT|XLY|Overturn quick union election rule
HR2312-119|+|DRI TXRH CAKE|XLY|Easier tipped wages
HR3495-119|+|EXPI COMP HLF|IWM|Agents and direct sellers stay contractors
HR5408-119|-|SBUX AMZN|XLY|Fast first union contracts
S1845-113|+|WMT DG|XLP|Extend jobless pay
HR1044-116|+|CTSH INFY|XLK|Lift country caps on skilled visas
S744-113|-|INFY CTSH|XLK|2013 immigration bill (visa outsourcing limits)
HR5038-116|+|FDP|XLP|Farm worker visas (2019)
HR1603-117|+|FDP|XLP|Farm worker visas (2021)
HR3218-115|+|LOPE STRA|XLY|Bigger GI Bill
HR1836-117|+|LOPE STRA|XLY|GI Bill for Guard and Reserve
HR10-113|+|LRN|XLY|Charter school money
HR4718-113|+|PCAR GATX|XLI|Permanent bonus depreciation
HR5771-113|+|PCAR GATX|XLI|2014 tax extenders
HR4457-113|+|TITN PCAR|XLI|Bigger small business write-offs
HR1957-116|+|THO WGO CWH|XLY|Great American Outdoors (RVs)
HR2853-119|+|TGT HD LOW|XLY|Organized retail theft bill
S649-113|-|RGR SWBI|XLY|2013 gun bill
S113.97|-|RGR SWBI|XLY|Manchin-Toomey background checks
S113.101|-|RGR SWBI|XLY|2013 assault weapons ban vote
S113.103|-|RGR SWBI|XLY|2013 magazine limit vote
S113.100|+|RGR SWBI|XLY|2013 concealed carry vote
S114.320|-|RGR SWBI|XLY|Background checks vote after San Bernardino
S114.448|-|RGR SWBI|XLY|Watch list gun vote after Orlando
HR1112-116|-|RGR SWBI|XLY|Longer gun check wait (2019)
HR1446-117|-|RGR SWBI|XLY|Longer gun check wait (2021)
HR7910-117|-|RGR SWBI|XLY|Protecting Our Kids gun bill
HR2377-117|-|RGR SWBI|XLY|Federal red flag law
HR1181-119|+|RGR SWBI|XLY|No card codes for gun shops
HR2189-119|+|AXON BYRN|IWM|Less-lethal weapons are not guns
HR7120-116|+|AXON|XLI|Police reform (body cameras, 2020)
HR1280-117|+|AXON|XLI|Police reform (body cameras, 2021)
HR5682-115|-|GEO CXW|IWM|First Step Act (House)
HR3003-115|+|GEO CXW|IWM|Sanctuary city penalties (2017)
HR3004-115|+|GEO CXW|IWM|Kate's Law (2017)
HR4760-115|+|GEO CXW|IWM|Border bill June 2018 (Goodlatte)
HR6136-115|+|GEO CXW|IWM|Border bill June 2018 (compromise)
HR3401-116|+|GEO CXW|IWM|2019 border money
HR7511-118|+|GEO CXW|IWM|Laken Riley Act (2024)
S4361-118|+|GEO CXW|IWM|2024 border deal
HR3486-119|+|GEO CXW|IWM|Longer sentences for illegal re-entry
S2-119|+|GEO CXW PLTR|IWM|2026 $70B immigration enforcement law
HR7744-119|+|GEO CXW|IWM|Homeland Security funding 2026
N115.59|+|GEO CXW|IWM|Sessions as attorney general (prisons)
N119.17|+|GEO CXW|IWM|Noem to lead Homeland Security
N119.33|+|GEO CXW|IWM|Bondi as attorney general
N119.722|+|GEO CXW|IWM|Mullin to lead Homeland Security
H118.1.654|-|LOPE STRA|XLY|Cut federal student aid
N115.54|+|LOPE STRA|XLY|DeVos to lead Education
N119.99|+|LOPE STRA|XLY|McMahon to lead Education
N113.222|-|MCD WMT|XLY|Griffin as union board lawyer
N117.273|-|SBUX AMZN|XLY|Abruzzo as union board lawyer
N117.127|-|UBER LYFT|IYT|Walsh to lead Labor (gig workers)
N117.256|-|UBER LYFT|IYT|Su to Labor (gig workers)
"""
FIRST = {l.split("|")[0] for l in M.strip().splitlines() if not l.startswith("#")}
M = M.rstrip() + "\n" + M2.strip()
rows = []
for l in M.strip().splitlines():
    if l.startswith("#"): continue
    k, s, t, e, n = l.split("|")
    rows.append((k, {"+": 1, "-": -1, "0": 0}[s], t.split(), "" if e == "SPY" else e, n))
# a law named in the map only from this date on (earlier text did not contain it)
ROW_START = {("HR815-118", "TikTok divestiture law"): "2024-04-15", ("HR5376-117", "Inflation Reduction Act (drug pricing)"): "2021-11-01"}
ROW_START.update({('HR925-116', 'Heroes Act hospital aid'): '2020-09-28',
 ('HR644-114', 'Tougher customs enforcement'): '2015-05-01',
 ('S2372-115', 'VA private care law (Optum network)'): '2018-05-01',
 ('S3373-117', 'Burn-pit benefits (disability exam contractors), Senate'): '2022-06-01',
 ('S2089-117', 'Keep Kids Fed school meals'): '2022-06-20',
 ('HR1957-116', 'Great American Outdoors (RVs)'): '2020-06-01'})
ROW_START.update({('HR1892-115', '2018 budget deal (drugmakers pay more in Medicare)'): '2018-02-05',
 ('HR1892-115', '2018 budget deal (fuel cell credit back)'): '2018-02-05',
 ('HR195-115', 'January 2018 funding deal delaying device tax'): '2018-01-17',
 ('HR1865-116', '2019 spending deal ending device tax'): '2019-12-16',
 ('HR1865-116', '2019 spending deal ending insurer tax'): '2019-12-16',
 ('HR1865-116', '2019 spending deal raising tobacco age to 21'): '2019-12-16',
 ('HR133-116', 'December 2020 relief (airline payroll aid)'): '2020-12-20',
 ('HR133-116', 'December 2020 relief (longer solar credit)'): '2020-12-20',
 ('HR5371-119', 'Shutdown deal that bans most hemp THC'): '2025-11-09',
 ('HR2577-114', 'Zika funding (Senate and final fights)'): '2016-05-01',
 ('HR2471-117', '2022 omnibus extending telehealth'): '2022-03-01',
 ('HR2617-117', '2022 omnibus carrying SECURE 2.0'): '2022-12-15',
 ('HR7148-119', '2026 spending law carrying PBM limits'): '2026-01-15',
 ('HR1625-115', '2018 omnibus (defense jump)'): '2018-03-15',
 ('HR3877-116', '2019 budget deal lifting defense caps'): '2019-07-15',
 ('HR5771-113', '2014 tax extenders'): '2014-11-15',
 ('S2943-114', 'Defense policy bill 2017 (final)'): '2016-06-01',
 ('HR3979-113', 'Defense policy bill 2015 (final)'): '2014-12-01',
 ('HR3304-113', 'Defense policy bill 2014 (final)'): '2013-12-01',
 ('S1356-114', 'Defense policy bill 2016 (final)'): '2015-11-01',
 ('HR83-113', '2014 spending deal carrying the swaps push-out repeal'): '2014-12-09',
 ('HR636-114', '2016 aviation law'): '2016-04-01',
 ('HR3236-114', 'Highway money patch (final July 2015)'): '2015-07-28',
 ('HR1868-117', 'Postpone Medicare payment cuts (spring 2021)'): '2021-03-01',
 ('S610-117', 'Postpone Medicare payment cuts (Dec 2021)'): '2021-12-01',
 ('S612-114', 'Ports and dredging law 2016'): '2016-12-01',
 ('HR3746-118', '2023 debt ceiling deal (ends student loan pause)'): '2023-05-28',
 ('HR3746-118', '2023 debt ceiling deal (approves Mountain Valley Pipeline)'): '2023-05-28',
 ('S2328-114', 'Puerto Rico debt restructuring (bond insurers)'): '2016-06-01',
 ('S722-115', 'Russia sanctions (Senate) 2017'): '2017-06-13',
 ('HR3967-117', 'Burn-pit benefits (disability exam contractors), House'): '2022-01-01',
 ('HR2775-113', 'Keep government funded (ends 2013 shutdown; contractors)'): '2013-10-15',
 ('HR268-116', 'Keep government funded (Jan 2019 votes; contractors)'): '2019-01-20',
 ('S4445-118', 'Right to IVF'): '2024-06-01',
 ('HR6157-115', 'Defense spending bill 2019'): '2018-06-01',
 ('S2-119', '2026 $70B immigration enforcement law'): '2026-01-01'})
# before these dates the ticker was a blank-cheque shell
LISTED = dict(OKLO="2024-05-10", SMR="2022-05-03", LUNR="2023-02-14", RKLB="2021-08-25", MP="2020-11-18", CHPT="2021-03-01", EVGO="2021-07-02",
              SOFI="2021-06-01", LCID="2021-07-26", USAR="2025-03-14", NEXT="2017-07-25", SKY="2018-06-04", BLNK="2018-02-14", JOBY="2021-08-11", ACHR="2021-09-17", IONQ="2021-10-01", ASTS="2021-04-07", COMP="2021-04-01", ALIT="2021-07-06")
