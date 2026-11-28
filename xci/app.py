import streamlit as st
import pandas as pd
import io
st.set_page_config(page_title="小红书资产反向指数",layout="wide")
st.title("小红书资产反向指数")
st.caption("研究原型｜仅使用授权真实样本｜非投资建议")
assets=["黄金","白银","A股","沪深300","恒生科技","纳斯达克100","标普500","比特币"]
cols=["date","asset","notes","bullish","bearish","fomo","interactions"]
st.download_button("下载数据录入模板",pd.DataFrame(columns=cols).to_csv(index=False).encode("utf-8-sig"),"xci_template.csv")
f=st.file_uploader("上传每日资产汇总 CSV",type="csv")
if not f:
    st.info("尚未接入真实数据源，暂无指数。请上传授权采集的每日汇总数据。")
    st.stop()
try:
    d=pd.read_csv(f)
    d=d[cols].copy()
    d["date"]=pd.to_datetime(d.date,errors="raise").dt.normalize()
    for c in cols[2:]:
        d[c]=pd.to_numeric(d[c],errors="raise")
    if d.isna().any().any() or (d[cols[2:]]<0).any().any() or (d.notes<=0).any() or ((d.bullish+d.bearish)>d.notes).any() or (d.fomo>d.notes).any() or d.duplicated(["date","asset"]).any():
        raise ValueError("存在缺失、负值、重复日期资产或情绪计数超出样本量")
except Exception as e:
    st.error(str(e))
    st.stop()
d=d[d.asset.isin(assets)].sort_values("date")
d["看涨净比例"]=(d.bullish-d.bearish)/d.notes
d["追涨比例"]=d.fomo/d.notes
d["互动均值"]=d.interactions/d.notes
def calc(g):
    g=g.sort_values("date").set_index("date")
    for c in ["notes","互动均值","看涨净比例","追涨比例"]:
        g[c+"_p"]=g[c].rolling("365D",min_periods=30).rank(pct=True)*100
    g["热度"]=.6*g.notes_p+.4*g["互动均值_p"]
    g["反向指数"]=100-(.15*g.notes_p+.10*g["互动均值_p"]+.50*g["看涨净比例_p"]+.25*g["追涨比例_p"])
    return g.reset_index()
if d.empty:
    st.warning("没有匹配的资产")
    st.stop()
out=pd.concat([calc(g) for _,g in d.groupby("asset")],ignore_index=True)
latest=out.sort_values("date").groupby("asset").tail(1).sort_values("反向指数")
st.dataframe(latest[["asset","date","notes","热度","反向指数","看涨净比例","追涨比例"]],hide_index=True)
a=st.selectbox("选择资产",sorted(out.asset.unique()))
days=st.selectbox("时间范围",[7,30,90,180,365],index=2)
g=out[out.asset==a].set_index("date")
g=g[g.index>=g.index.max()-pd.Timedelta(days=days-1)]
st.line_chart(g[["热度","反向指数"]])
st.caption("至少30个有效日才计算；365日滚动百分位。权重未经回测。样本口径须一致；缺失不填零。热度与方向分开显示。")
st.download_button("导出指数",out.to_csv(index=False).encode("utf-8-sig"),"xci_results.csv")
