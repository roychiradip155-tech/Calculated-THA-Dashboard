import io
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title='Calculated THA | Bayer Process', page_icon='🧪', layout='wide')
st.title('🧪 Calculated THA Dashboard')
st.caption('Process-based THA calculation reconstructed from THA Prediction 23-26 1.xlsx (Sheet2). This is not the ML-predicted THA.')
FIELDS=['Mix Liq Ratio','Blow Off Ratio','Blow Off Conc','Dig-1 Temp','Blow Off Temp','Mix Liq Flow','Slurry Flow','Slurry Density','Ball Mill Density']
DEFAULTS=[1.0,1.1,150.0,145.0,105.0,100.0,50.0,1.5,1.7]

def calculate(df):
    d=df.copy()
    for col in FIELDS:
        d[col]=pd.to_numeric(d[col],errors='coerce')
    h=d['Mix Liq Flow'];i=d['Slurry Flow'];j=d['Slurry Density'];o=d['Ball Mill Density']
    with np.errstate(divide='ignore',invalid='ignore',over='ignore'):
        d['Mix Cp']=(0.85*h*1.28+i*j*0.25)/(h*1.28+i*j)
        d['Mix Den']=(h*1.28+i*j)/(h+i)
        d['RC Gen']=((h+i)*d['Mix Den']*d['Mix Cp']*(d['Dig-1 Temp']-d['Blow Off Temp']))/540
        d['Total Flow']=h+i-d['RC Gen']
        d['Alumina IN Blow Off']=(d['Blow Off Ratio']-d['Mix Liq Ratio'])*d['Total Flow']*d['Blow Off Conc']/1000
        d['Ball Mill Solids']=(2.8*(o-1.28))/(o*(2.8-1.28))*100
        d['Calculated THA']=d['Alumina IN Blow Off']/((i*j)*(d['Ball Mill Solids']/100))*100
    valid=(d[FIELDS].notna().all(axis=1)&(h>=0)&(i>0)&(j>0)&(o>1.28)&np.isfinite(d['Calculated THA'])&(d['Ball Mill Solids']>0)&(h+i>0))
    d['Validation']=np.where(valid,'OK','Review inputs: missing/invalid values or zero/negative solids')
    d.loc[~valid,'Calculated THA']=np.nan
    return d

manual,bulk,method=st.tabs(['Manual calculation','Excel bulk calculation','Calculation methodology'])
with manual:
    st.subheader('Enter operating parameters')
    with st.form('manual'):
        cols=st.columns(3)
        values={k:cols[n%3].number_input(k,value=float(DEFAULTS[n]),format='%.4f') for n,k in enumerate(FIELDS)}
        submit=st.form_submit_button('Calculate THA',type='primary')
    if submit:
        result=calculate(pd.DataFrame([values])).iloc[0]
        if result['Validation']!='OK':st.error(result['Validation'])
        else:
            st.metric('Calculated THA',f"{result['Calculated THA']:,.2f}")

with bulk:
    st.write('Upload an Excel workbook with the nine input columns. Your source workbook can also be uploaded directly if its raw inputs have cached values.')
    template=pd.DataFrame(columns=FIELDS)
    st.download_button('Download input template',data=template.to_csv(index=False).encode(),file_name='tha_input_template.csv',mime='text/csv')
    up=st.file_uploader('Upload .xlsx or .csv',type=['xlsx','csv'])
    if up:
        try:
            data=pd.read_excel(up,sheet_name='Sheet2' if 'Sheet2' in pd.ExcelFile(up).sheet_names else 0,engine='openpyxl') if up.name.lower().endswith('.xlsx') else pd.read_csv(up)
            missing=[c for c in FIELDS if c not in data.columns]
            if missing:st.error('Missing input columns: '+', '.join(missing))
            else:
                out=calculate(data)
                a,b,c=st.columns(3)
                a.metric('Rows',len(out));b.metric('Valid calculations',int((out.Validation=='OK').sum()));c.metric('Average Calculated THA',f"{out['Calculated THA'].mean():.2f}" if out['Calculated THA'].notna().any() else 'N/A')
                st.dataframe(out,use_container_width=True)
                if 'Date' in out and out['Calculated THA'].notna().any():
                    plot=out[['Date','Calculated THA']].copy();plot['Date']=pd.to_datetime(plot['Date'],errors='coerce');plot=plot.dropna().set_index('Date').sort_index()
                    if not plot.empty:st.line_chart(plot)
                buf=io.BytesIO()
                with pd.ExcelWriter(buf,engine='openpyxl') as writer:out.to_excel(writer,index=False,sheet_name='Calculated THA')
                st.download_button('Download calculated results',buf.getvalue(),'calculated_tha_results.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        except Exception as exc:st.error(f'Unable to read workbook: {exc}')
with method:
    st.markdown('''**Exact formulas from Sheet2 (row 2):**

- Mix Cp = `(0.85 × Mix Liq Flow × 1.28 + Slurry Flow × Slurry Density × 0.25) / (Mix Liq Flow × 1.28 + Slurry Flow × Slurry Density)`
- Mix Den = `(Mix Liq Flow × 1.28 + Slurry Flow × Slurry Density) / (Mix Liq Flow + Slurry Flow)`
- RC Gen = `(Mix Liq Flow + Slurry Flow) × Mix Den × Mix Cp × (Dig-1 Temp − Blow Off Temp) / 540`
- Total Flow = `Mix Liq Flow + Slurry Flow − RC Gen`
- Alumina IN Blow Off = `(Blow Off Ratio − Mix Liq Ratio) × Total Flow × Blow Off Conc / 1000`
- Ball Mill Solids (%) = `2.8 × (Ball Mill Density − 1.28) / (Ball Mill Density × (2.8 − 1.28)) × 100`
- **Calculated THA** = `Alumina IN Blow Off / (Slurry Flow × Slurry Density × Ball Mill Solids / 100) × 100`

Constants are carried over from the workbook, not independently calibrated. Confirm engineering units and operating validity before production use. Rows with invalid density or denominators are flagged rather than silently calculated.''')
