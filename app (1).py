def bill(rows, budget):
    # Whole rupee prices and integer percentages give exact paisa totals.
    gross = sum(p*q*100 for _,p,q,d in rows)
    saved = sum(p*q*d for _,p,q,d in rows)
    total = gross-saved
    return gross, saved, total, budget*100-total

def money(paisa):
    return f"Rs {paisa/100:,.2f}"

import os
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Grocery Shopping Assistant", page_icon="🛒", layout="wide")
st.title("🛒 Grocery Shopping Assistant")
st.caption("Sample prices in Pakistani rupees • Edit prices to match your store.")
catalog = {"Rice · kg":350,"Flour · kg":150,"Milk · litre":220,"Eggs · dozen":360,
           "Oil · litre":550,"Sugar · kg":170,"Tea · 250 g":490,"Lentils · kg":320,
           "Chicken · kg":650,"Potatoes · kg":90,"Onions · kg":110,"Apples · kg":280,
           "Bananas · dozen":180,"Bread · loaf":160,"Yogurt · kg":250}
left,right = st.columns([2,1])
with left:
    selected = st.multiselect("Choose products",list(catalog),default=list(catalog)[:3])
    rows = []
    if selected:
        for col,label in zip(st.columns([3,2,2,2]),["Product","Unit price","Quantity","Discount %"]):
            col.markdown(f"**{label}**")
    for name in selected:
        a,b,c,d = st.columns([3,2,2,2])
        a.write(name)
        def field(col,label,low,high,start):
            return col.number_input(label+" "+name,low,high,start,step=1,label_visibility="collapsed")
        rows.append((name,field(b,"Price",0,1000000,catalog[name]),field(c,"Quantity",1,999,1),field(d,"Discount",0,100,0)))
    if not rows:
        st.info("Choose a product to start your basket.")
with right:
    with st.container(border=True):
        budget = st.number_input("Shopping budget (PKR)",0,100000000000,3000,step=100)
        gross,saved,total,balance = bill(rows,budget)
        st.metric("Total after discounts",money(total))
        st.write("Subtotal",money(gross))
        st.write("You save",money(saved))
        if budget:
            st.progress(min(1.0,total/(100*budget)),text=f"{total/budget:.1f}% of budget used")
        if balance<0:
            st.error("Over budget by "+money(-balance))
        elif balance==0:
            st.info("Exactly on budget")
        else:
            st.success(money(balance)+" remaining")
if rows:
    st.subheader("Itemised receipt")
    receipt = pd.DataFrame([(n,p,q,d,p*q*d/100,p*q*(100-d)/100) for n,p,q,d in rows],
        columns=["Product","Price (PKR)","Quantity","Discount %","Saved (PKR)","Total (PKR)"])
    st.dataframe(receipt,hide_index=True,use_container_width=True)
    st.download_button("Download receipt",receipt.to_csv(index=False,float_format="%.2f"),"groceries.csv","text/csv")
    st.subheader("Shopping advice")
    key = os.getenv("Test") or os.getenv("GROQ_API_KEY")
    if not key:
        try:
            key = st.secrets.get("Test")
        except FileNotFoundError:
            key = None
    if not key:
        st.caption("Set the Test secret and restart the app to enable AI advice.")
    else:
        st.caption("Requesting advice sends your receipt and budget to Groq.")
        if st.button("Get Groq suggestions",type="primary"):
            from groq import Groq
            try:
                with st.spinner("Reviewing your basket…"):
                    result = Groq(api_key=key,timeout=20,max_retries=1).chat.completions.create(
                        model=os.getenv("GROQ_MODEL","llama-3.3-70b-versatile"),
                        messages=[{"role":"system","content":"Give two concise practical shopping tips using only these products. If over budget, suggest quantity reductions or removals using discounted prices. Otherwise suggest a meal or storage idea. Never invent prices or deals."},
                        {"role":"user","content":f"Budget PKR {budget}, total {money(total)}, signed balance {money(balance)}. "+receipt.to_csv(index=False)}],
                        temperature=0.2,max_tokens=300)
                st.session_state.advice = (rows,budget,result.choices[0].message.content)
            except Exception:
                st.session_state.pop("advice",None)
                st.warning("Groq is unavailable. Check your key, model and quota. Your receipt is still available.")
        advice = st.session_state.get("advice")
        if advice and advice[:2]==(rows,budget):
            st.text(advice[2])
