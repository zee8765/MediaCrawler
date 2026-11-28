import streamlit as st
import pandas as pd
import urllib.parse as u
import urllib.request as req
import xml.etree.ElementTree as ET
st.set_page_config(page_title="全网资产搜索热度",layout="wide")
st.title("全网资产搜索热度")
st.caption("免费查询｜不计算反向指数｜不使用模拟数据")
assets=["黄金","白银","A股","沪深300","恒生科技","纳斯达克100","标普500","比特币","半导体","人工智能"]
a=st.selectbox("资产",assets)
q=st.text_input("搜索关键词",a)
days=st.selectbox("时间范围",[7,30,90,180,365],index=2)
geo=st.selectbox("Google 地区",["全球","香港","台湾","美国"])
g={"全球":"","香港":"HK","台湾":"TW","美国":"US"}[geo]
url="https://trends.google.com/trends/explore?"+u.urlencode({"q":q,"date":f"today {days}-d" if days in [7,30,90] else "today 12-m" if days==365 else (pd.Timestamp.today().normalize()-pd.Timedelta(days=179)).strftime("%Y-%m-%d")+" "+pd.Timestamp.today().strftime("%Y-%m-%d"),"geo":g})
# Google accepts custom dates for arbitrary windows.
url="https://trends.google.com/trends/explore?"+u.urlencode({"q":q,"date":(pd.Timestamp.today().normalize()-pd.Timedelta(days=days-1)).strftime("%Y-%m-%d")+" "+pd.Timestamp.today().strftime("%Y-%m-%d"),"geo":g})
st.link_button("查看 Google 真实历史搜索热度",url)
st.caption("Google 官方网页提供相对搜索热度，0–100，不是搜索次数。")
st.subheader("各平台查询")
for name,link,desc in [
("小红书","https://www.xiaohongshu.com/search_result?"+u.urlencode({"keyword":q}),"笔记搜索；无已验证免费历史搜索指数接口"),
("百度指数","https://index.baidu.com/","官方指数查询，关键词权限可能受限"),
("抖音","https://trendinsight.oceanengine.com/","巨量算数入口，可能需要登录"),
("微信","https://weixin.qq.com/","在微信内搜索「微信指数」，输入关键词；综合热度不是搜索次数"),
("微博","https://s.weibo.com/weibo?"+u.urlencode({"q":q}),"公开讨论搜索，不等于搜索量")]:
    st.link_button(name,link)
    st.caption(desc)
st.subheader("Google 实时热搜（独立数据）")
region=st.selectbox("热搜地区",["HK","TW","US","JP"])
@st.cache_data(ttl=3600)
def rss(region):
    with req.urlopen("https://trends.google.com/trending/rss?geo="+region,timeout=15) as r:
        root=ET.fromstring(r.read())
    return [{"热搜词":i.findtext("title"),"近似搜索量":i.findtext("{https://trends.google.com/trending/rss}approx_traffic") or i.findtext("{https://trends.google.com/trends/trendingsearches/daily}approx_traffic") or "未提供","发布时间":i.findtext("pubDate")} for i in root.findall("./channel/item")]
try:
    rows=rss(region)
    if rows: st.dataframe(pd.DataFrame(rows),hide_index=True)
    else: st.info("当前没有返回热搜条目")
except Exception:
    st.warning("实时热搜暂时无法连接，未填充虚假数据。")
st.caption("实时热搜不是指定资产的历史搜索量；未上榜不代表零搜索。缓存一小时，打开网页时刷新。")
with st.expander("可选：导入已获取的真实历史指数"):
    st.caption("CSV字段：date,platform,keyword,value。仅比较同平台同口径的历史变化。")
    f=st.file_uploader("历史数据 CSV",type="csv")
    if f:
        try:
            d=pd.read_csv(f)
            d=d[["date","platform","keyword","value"]].copy()
            d.date=pd.to_datetime(d.date,errors="raise")
            d.value=pd.to_numeric(d.value,errors="raise")
            d=d[(d.keyword==q)&(d.date>=pd.Timestamp.today().normalize()-pd.Timedelta(days=days-1))]
            for p,h in d.groupby("platform"):
                st.write(p)
                st.line_chart(h.sort_values("date").set_index("date").value)
            if d.empty: st.info("所选关键词和时间范围无数据")
        except Exception as e: st.error(str(e))
