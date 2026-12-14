BEGIN{FS=","}
FNR==1{for(i=1;i<=NF;i++)c[$i]=i; tk=FILENAME; sub(/\.csv/,"",tk); n++}
{r=$1; v[tk,r,"cagr"]=$c["cagr"]; v[tk,r,"sh"]=$c["sharpe"]; v[tk,r,"dd"]=$c["max_dd"]; v[tk,r,"h1"]=$c["cagr 2020-22"]; v[tk,r,"h2"]=$c["cagr 2023+"]; seen[tk]=1}
END{split("adaptive|adaptive +roll|adaptive2|adaptive2 +roll|adaptive3|adaptive3 +roll",R,"|")
 for(k=1;k<=6;k++){rr=R[k]; m=0;p=0;both=0;sh=0;dd=0;cg=0;sc=0;sb=0
  for(t in seen){if(v[t,rr,"cagr"]=="")continue; m++; p+=v[t,rr,"cagr"]>0; sc+=v[t,rr,"cagr"]; sb+=v[t,"buy-hold","cagr"]
   h1=v[t,rr,"h1"]; both+=(v[t,rr,"h2"]>0 && (h1=="" || h1>0)); sh+=v[t,rr,"sh"]>=v[t,"buy-hold","sh"]; dd+=v[t,rr,"dd"]>v[t,"buy-hold","dd"]; cg+=v[t,rr,"cagr"]>=v[t,"buy-hold","cagr"]}
  printf "%-16s names %d  profitable %d  both halves + %d  sharpe>=BH %d  smaller DD %d  cagr>=BH %d  mean cagr %.1f vs BH %.1f\n",rr,m,p,both,sh,dd,cg,100*sc/m,100*sb/m}
 for(t in seen) if(v[t,"adaptive2","cagr"]!="") printf "%-6s BH %5.1f/%4.2f/%4.0f  A %5.1f/%4.2f/%4.0f h1 %4.0f h2 %4.0f  A2 %5.1f/%4.2f/%4.0f h1 %4.0f h2 %4.0f\n",t,100*v[t,"buy-hold","cagr"],v[t,"buy-hold","sh"],100*v[t,"buy-hold","dd"],100*v[t,"adaptive","cagr"],v[t,"adaptive","sh"],100*v[t,"adaptive","dd"],100*v[t,"adaptive","h1"],100*v[t,"adaptive","h2"],100*v[t,"adaptive2","cagr"],v[t,"adaptive2","sh"],100*v[t,"adaptive2","dd"],100*v[t,"adaptive2","h1"],100*v[t,"adaptive2","h2"]}
