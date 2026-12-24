from thetadata import ThetaClient
import inspect
print([m for m in dir(ThetaClient) if 'list' in m])
for m in [m for m in dir(ThetaClient) if 'option_list' in m]:
    print(m, inspect.signature(getattr(ThetaClient, m)))
