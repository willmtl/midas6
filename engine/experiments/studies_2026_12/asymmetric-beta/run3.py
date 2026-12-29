from study import *
for W in(3,4):
    D=build(W,-.03,delay=1);F=first(D);print('enter next close W',W,spread(F,F.cap<=.5,F.cap.between(.5,1.5)))
    D=build(W,-.03,up=True);F=first(D);print('mirror: QQQ up 3%, stock lags',spread(F,F.cap<=.5,F.cap.between(.5,1.5)),F.d.nunique())
print('latest',idx[-1]);
for W in (3,4):
    b,c,rs=beta(W);d=idx[-1];QR=(q/q.shift(W)-1)
    print(W,'QQQ last10',(QR.tail(10)*100).round(2).tolist())
