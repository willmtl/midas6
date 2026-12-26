import requests
U = ['https://marsapi.ams.usda.gov/services/v1.2/reports/2848',
     'https://mymarketnews.ams.usda.gov/public_data?slug_id=2848',
     'https://www.ams.usda.gov/mnreports/ams_2848.pdf',
     'https://www.aphis.usda.gov/livestock-poultry-disease/avian/avian-influenza/hpai-detections/commercial-backyard-flocks',
     'https://publicdashboards.dl.usda.gov/t/MRP_PUB/views/VS_Avian_HPAIConfirmedDetections2022/HPAI2022ConfirmedDetections.csv']
for u in U:
    try:
        r = requests.get(u, timeout=30, headers={'User-Agent': 'Mozilla/5.0'}); print(r.status_code, len(r.content), r.headers.get('content-type'), u); print('   ', r.text[:200].replace('\n', ' '))
    except Exception as e: print('ERR', u, e)
