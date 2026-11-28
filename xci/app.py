import streamlit as st
import pandas as pd
import urllib.parse as u
import urllib.request as req
import json
st.set_page_config(page_title="资产搜索热度监测",layout="wide")
st.title("资产搜索热度监测")
st.caption("Google Trends 相对搜索热度｜免费实验接口｜非实际搜索次数")
assets=["黄金","白银","A股","沪深300","恒生科技","纳斯达克100","标普500","比特币","半导体","人工智能"]
days=st.selectbox("时间范围",[7,30,90,180,365],index=2)
geo=st.selectbox("地区",["全球","香港","台湾","美国"])
g={"全球":"","香港":"HK","台湾":"TW","美国":"US"}[geo]
end=pd.Timestamp.now(tz="UTC").date()
start=end-pd.Timedelta(days=days-1)
period=f"{start} {end}"
group=st.radio("显示方式",["单个资产","多资产比较"],horizontal=True)
if group=="单个资产":
    a=st.selectbox("资产",assets)
    terms=[st.text_input("关键词",a)]
else:
    terms=st.multiselect("选择资产（最多5个，同一尺度）",assets,default=assets[:5],max_selections=5)
terms=[x.strip() for x in terms if x.strip()]
if not terms: st.stop()
base="https://trends.google.com/trends/api/"
def get_json(endpoint,params):
    url=base+endpoint+"?"+u.urlencode(params)
    with req.urlopen(url,timeout=20) as r:
        s=r.read().decode("utf-8")
    return json.loads(s[s.index("{"):])
@st.cache_data(ttl=21600,show_spinner=False)
def trends(terms,period,geo):
    payload={"comparisonItem":[{"keyword":x,"geo":geo,"time":period} for x in terms],"category":0,"property":""}
    data=get_json("explore",{"hl":"en-US","tz":0,"req":json.dumps(payload)})
    w=next(x for x in data["widgets"] if x["id"]=="TIMESERIES")
    result=get_json("widgetdata/multiline",{"hl":"en-US","tz":0,"req":json.dumps(w["request"]),"token":w["token"]})
    rows=[]
    for item in result["default"]["timelineData"]:
        if item.get("isPartial"): continue
        values=item["value"]
        valid=item.get("hasData",[True]*len(terms))
        rows.append({"日期":pd.to_datetime(int(item["time"]),unit="s"),**{k:v if ok else None for k,v,ok in zip(terms,values,valid)}})
    if not rows: raise ValueError("无历史数据")
    return pd.DataFrame(rows).set_index("日期")
try:
    with st.spinner("获取真实搜索趋势…"):
        d=trends(tuple(terms),period,g)
    st.line_chart(d)
    st.dataframe(d.tail(10),use_container_width=True)
    st.download_button("下载历史数据",d.to_csv().encode("utf-8-sig"),"google_trends.csv")
    st.caption("同一次查询中的关键词共享0–100尺度；不同查询不可直接比较。最近未完成周期不显示。")
except Exception:
    st.warning("Google 免费网页接口暂时无法返回数据，可能是接口限制或网络问题。没有生成模拟曲线。")
url="https://trends.google.com/trends/explore?"+u.urlencode({"q":",".join(terms),"date":period,"geo":g})
st.link_button("Google 官方趋势（备用查询）",url)
st.caption("数据按访问触发获取，成功结果缓存6小时；不是后台每日定时采集。")
st.subheader("其他平台")
st.info("小红书、百度、微信、抖音、微博：尚无经过验证的免费历史搜索数据接口，暂不展示曲线。")
