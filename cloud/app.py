"""DawaLens private cloud edition. Fail closed before any personal input."""
from pathlib import Path
import hashlib,hmac,time,sys,io,shutil,subprocess
import streamlit as st
import cloud_core as core

ROOT=Path(__file__).resolve().parents[1]
st.set_page_config(page_title="DawaLens · Private catalogue",page_icon=str(ROOT/"frontend/logo.svg"),layout="wide")
st.markdown("""<style>
:root{--ink:#103b40;--mint:#a6f1d0} .stApp{background:#f3f6f3;color:var(--ink)}
[data-testid="stMainBlockContainer"]{max-width:1100px;padding-top:2.4rem}
h1,h2,h3{color:#103b40}.dl-hero{background:radial-gradient(circle at 82% 38%,#246966,#073e42 53%,#063439);color:#fff;padding:35px 45px;border-radius:24px;display:flex;align-items:center;justify-content:space-between;overflow:hidden;min-height:245px;gap:20px;margin-bottom:20px}.dl-hero small{font:700 .76rem monospace;color:#a0edd2;letter-spacing:.08em}.dl-hero h1{color:#fff!important;font-size:clamp(2.5rem,5vw,4.4rem);line-height:1.03;letter-spacing:-.065em;margin:.8rem 0}.dl-hero em{color:#a6f1d0;font:italic 1em Georgia,serif}.dl-hero p{color:#e0f5ed;max-width:580px}.dl-cube{position:relative;flex:none;width:150px;height:150px;perspective:650px}.dl-cube .sheet{width:102px;height:133px;border-radius:13px;background:#81c9b9;position:absolute;top:10px;left:14px;transform:rotate(-18deg);box-shadow:0 10px 18px #06333980}.dl-cube .sheet:nth-child(2){background:#b4edd9;transform:rotate(3deg);left:26px}.dl-cube .sheet:nth-child(3){background:#edfdf5;transform:rotate(15deg);left:39px;padding:15px;color:#103b40;font:bold 12px Arial}.dl-cube .sheet:nth-child(3):after{content:"";display:block;margin-top:18px;background:repeating-linear-gradient(90deg,#21534f 0 2px,transparent 2px 5px);height:20px}.dl-cube .loop{position:absolute;left:63px;top:33px;width:67px;height:67px;border:8px solid #f0fff6;border-radius:50%;box-shadow:3px 5px 10px #06333970;background:#a6f1d055}.dl-cube .loop:after{content:"";position:absolute;width:12px;height:48px;left:54px;top:45px;background:#a6f1d0;transform:rotate(-40deg);border-radius:8px}
@media(max-width:600px){.dl-hero{padding:24px;min-height:200px}.dl-cube{display:none}.dl-hero h1{font-size:2.6rem}} 
</style><div class="dl-hero"><div><small>DAWALENS / PRIVATE EDUCATIONAL EDITION</small><h1>Look closer at<br><em>the label.</em></h1><p>Real catalogue retrieval, Linux OCR and optional speech processing. Review the printed identity; never use the app for treatment decisions.</p></div><div class="dl-cube" aria-hidden="true"><span class="sheet"></span><span class="sheet"></span><span class="sheet">DawaLens<br>LABEL</span><span class="loop"></span></div></div>""",unsafe_allow_html=True)

def secret_hash():
    try:
        h=str(st.secrets["DAWALENS_ACCESS_HASH"])
    except Exception:return ""
    return h if len(h)==64 and all(x in "0123456789abcdef" for x in h) else ""
def check_auth():
    configured=secret_hash()
    if not configured:
        st.warning("Private deployment is locked. The owner must configure access before catalogue, image or voice inputs are enabled.")
        st.stop()
    now=time.time()
    if st.session_state.get("unlocked_until",0)>now:return
    st.session_state.pop("unlocked_until",None)
    for key in list(st.session_state):
        if key.startswith(("dl_","ocr_","voice_","answer_","audio_","scan_","consent_")):st.session_state.pop(key,None)
    st.subheader("Private sign-in")
    st.caption("Only authorized owner access. Use the private access phrase in your setup file.")
    if st.session_state.get("unlock_error"):st.error("Access phrase not accepted.")
    def unlock():
        entered=str(st.session_state.get("phrase",""))
        valid=hmac.compare_digest(hashlib.sha256(entered.encode()).hexdigest(),configured)
        st.session_state["phrase"]=""
        if valid:
            st.session_state["unlocked_until"]=time.time()+45*60
            st.session_state.pop("unlock_error",None)
        else:st.session_state["unlock_error"]=True
    st.text_input("Private access phrase",type="password",key="phrase",max_chars=100)
    st.button("Unlock",on_click=unlock,type="primary")
    st.stop()
check_auth()

def reset(clear_auth=False):
    for key in list(st.session_state):
        if key.startswith(("dl_","ocr_","voice_","answer_","audio_","scan_","consent_")) or key in ("phrase","unlock_error"):
            st.session_state.pop(key,None)
    if clear_auth:st.session_state.pop("unlocked_until",None)
    st.session_state["epoch"]=st.session_state.get("epoch",0)+1
    st.rerun()

left,right=st.columns([4,1])
with left:st.caption("PRIVATE SESSION · Snapshot records, not clinical guidance or real-time registration data")
with right:
    if st.button("Lock / clear",use_container_width=True):reset(True)
st.warning("For emergencies, contact local emergency services immediately. Do not share health or patient information. No dosage, treatment, substitution, diagnosis or medication recommendations.")

ur=st.toggle("اردو interface guidance",key="dl_urdu")
def t(en,urdu):return urdu if ur else en
if st.button(t("Clear session inputs","موجودہ معلومات صاف کریں"),key="dl_clear"):reset()
epoch=st.session_state.get("epoch",0)
def save_lookup(value):
    st.session_state["answer_lookup"]=core.lookup(value)
    st.session_state.pop("audio_output",None)
def show_result():
    result=st.session_state.get("answer_lookup")
    if not result:return
    if result["status"]=="emergency":st.error(result["message"]);return
    if result["status"]=="unsupported":st.info(result["message"]);return
    st.subheader(t("Stored identity record","محفوظ شناختی ریکارڈ") if result["status"]=="identity" else t("Compare candidate records","ممکنہ ریکارڈ کا موازنہ"))
    st.info(result["message"])
    for i,item in enumerate(result["records"]):
        with st.container(border=True):
            st.markdown("**"+str(item.get("name",""))+"**")
            data=[]
            labels={"code":"Stored code","country":"Market","ingredient":"Ingredient field in stored source","form":"Recorded product form/strength (not a dose)","packager":"Packager","manufacturer":"Manufacturer","pack":"Pack","effective":"Pricing effective date (not registration)","updated":"Snapshot label date","version":"Label version","source_type":"Source type"}
            for k,title in labels.items():
                if item.get(k) is not None:data.append({"Field":title,"Stored metadata":str(item[k])})
            if data:st.dataframe(data,use_container_width=True,hide_index=True)
            if item.get("source"):st.link_button("Open original source",item["source"])
            if result["status"]=="identity" and item.get("code"):
                if st.button(t("Read recorded name","محفوظ نام سنیں"),key=f"audio_speak_{i}"):
                    try:st.session_state["audio_output"]=core.speak_label(item)
                    except Exception:st.warning("Speech service is unavailable; text is still available.")
            elif item.get("code"):
                if st.button("Check exact stored code "+str(item["code"]),key=f"answer_code_{i}"):
                    save_lookup(str(item["code"]));st.rerun()
    if result.get("truncated"):st.caption("Only the first 30 candidate records are shown. Refine the search by code.")
    audio=st.session_state.get("audio_output")
    if audio:st.audio(audio,format="audio/wav")

search,scan,voice,library,checks=st.tabs([t("Catalogue search","نام / کوڈ تلاش"),t("Label OCR","لیبل OCR"),t("Voice","آواز"),t("Catalogue","فہرست"),t("System checks","جانچ")])
with search:
    st.subheader(t("Find a stored label","محفوظ لیبل تلاش کریں"))
    st.caption(t("Type only a printed name or code. Check the original source and confirm the exact code, market and manufacturer.","صرف پیک پر درج نام یا کوڈ لکھیں۔ اصل ذریعہ اور مکمل کوڈ ملائیں۔"))
    with st.form("dl_search_form"):
        query=st.text_input(t("Printed product name or code","پیک کا نام یا کوڈ"),max_chars=120,key="dl_search_term")
        submitted=st.form_submit_button(t("Search catalogue","فہرست میں تلاش"),type="primary")
    if submitted:save_lookup(query)
    cols=st.columns(3)
    for col,label in zip(cols,("Panadol","PK 101138","50580-937")):
        if col.button(label,key="dl_sample_"+label):save_lookup(label)
    show_result()
with scan:
    st.subheader(t("Read a printed label","لیبل پڑھیں"))
    st.caption("Real English printed-text OCR via Linux Tesseract. Upload only a cropped label with no names, prescription, personal health details or patient information. Images are processed in this private cloud session, not on your device.")
    consent=st.checkbox("I have removed all personal information and consent to private cloud processing.",key="consent_photo")
    if consent:
        image=st.file_uploader("Choose a cropped JPEG, PNG or WebP",type=["jpg","jpeg","png","webp"],key=f"scan_file_{epoch}",accept_multiple_files=False)
        if image and st.button("Read label text",type="primary",key="scan_read"):
            try:
                with st.spinner("Reading printed English label…"):result=core.ocr_image(image.getvalue())
                st.session_state["ocr_text"]=result or ""
                st.session_state.pop("ocr_readback",None)
                st.session_state.pop("ocr_confirmed",None)
                if not result:st.warning("No text detected. Try a clearer image or manual code.")
            except Exception:st.warning("OCR unavailable or invalid/oversized image. Enter the printed code manually.")
        if "ocr_text" in st.session_state:
            st.text_area("Detected text — review carefully; not an identification",value=st.session_state["ocr_text"],disabled=True,height=100,key="ocr_readback")
            with st.form("ocr_confirm"):
                key=st.text_input("Manually confirm the printed product name or exact code",max_chars=120,key="ocr_confirmed")
                find=st.form_submit_button("Confirm and search")
            if find:save_lookup(key);st.rerun()
        if st.button("Remove photo and OCR text",key="scan_clear"):reset()
    else:
        for k in ("ocr_text","ocr_readback","ocr_confirmed"):st.session_state.pop(k,None)
        st.info("Photo input stays disabled until consent is checked.")
with voice:
    st.subheader(t("Transcribe a short label","مختصر نام کی آواز لکھیں"))
    st.caption("Actual multilingual Whisper base (CPU int8) runs in the private server. Do not record people or health information. Record only a printed product name or code, up to 15 seconds. Transcription may be wrong; review it before searching. No automatic medical translation.")
    consent=st.checkbox("I consent to private cloud processing of a short, non-personal label recording.",key="consent_voice")
    @st.cache_resource(show_spinner=False)
    def load_whisper():
        return core.make_model()
    if consent:
        language=st.selectbox("Spoken language",["auto","en","ur"],key="voice_language")
        clip=st.audio_input("Record label name or code",sample_rate=16000,key=f"voice_clip_{epoch}")
        if clip and st.button("Transcribe recording",type="primary",key="voice_run"):
            try:
                with st.spinner("Loading local speech model if needed, then transcribing…"):
                    core.validate_audio(clip.getvalue())
                    transcript=core.transcribe(clip.getvalue(),load_whisper(),language)
                if core.emergency(transcript):st.error(core.URGENT_TEXT)
                else:
                    st.session_state["voice_text"]=transcript
                    st.session_state.pop("voice_confirmed",None)
                    if not transcript:st.warning("No speech detected. Use manual entry.")
            except Exception:st.warning("Voice processing unavailable or recording too long. Use text search.")
        if "voice_text" in st.session_state:
            with st.form("voice_confirm_form"):
                q=st.text_input("Review and correct the transcript",value=st.session_state["voice_text"],max_chars=120,key="voice_confirmed")
                ok=st.form_submit_button("Confirm and search")
            if ok:save_lookup(q);st.rerun()
        if st.button("Discard recording and transcript",key="voice_clear"):reset()
    else:
        for k in ("voice_text","voice_confirmed"):st.session_state.pop(k,None)
        st.info("Recording input remains disabled until consent is checked.")
with library:
    st.subheader("Stored catalogue")
    st.caption("Featured Pakistan and US records plus additional DRAP snapshot titles. These records are not current registration, availability or treatment guidance. For an exact match, compare the printed code and original source.")
    st.dataframe([{"Code":p["code"],"Name":p["name"],"Market":p["country"]} for p in core.rag.PK_RECORDS+core.rag.LABELS],use_container_width=True,hide_index=True)
    with st.expander("Additional catalogue titles"):
        st.dataframe([{"Stored title":n} for n in core.rag.catalogue_titles()],use_container_width=True,hide_index=True)
with checks:
    st.subheader("Actual runtime checks")
    st.markdown("Checks use only synthetic data. These tests do not measure clinical accuracy, full OCR/voice accuracy or real-world reliability.")
    st.write({"Linux OCR executable":bool(shutil.which("tesseract")),"Linux English speech executable":bool(shutil.which("espeak-ng")),"Featured catalogue records":len(core.rag.PK_RECORDS+core.rag.LABELS),"Additional snapshot titles":len(core.rag.catalogue_titles())})
    if st.button("Run catalogue tests",key="dl_test_catalogue"):
        result=(core.lookup("PK 101138")["status"]=="identity" and core.lookup("Panadol")["status"]=="candidates" and core.lookup("unrecognized-request")["status"]=="unsupported")
        (st.success if result else st.error)("Catalogue functional checks passed." if result else "Catalogue functional checks failed.")
    if st.button("Run real OCR test (synthetic)",key="dl_test_ocr"):
        try:
            from PIL import Image,ImageDraw,ImageFont
            img=Image.new("RGB",(700,220),"white");draw=ImageDraw.Draw(img)
            font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",44)
            draw.text((28,25),"SILVER KITE",font=font,fill="black");draw.text((28,110),"123456",font=font,fill="black")
            raw=io.BytesIO();img.save(raw,format="PNG");detected=core.ocr_image(raw.getvalue())
            st.code(detected)
            if "SILVER KITE" in " ".join(detected.upper().split()) and "123456" in detected:st.success("Actual synthetic OCR passed.")
            else:st.warning("OCR ran; expected text did not fully match.")
        except Exception:st.warning("OCR test could not run on the current server.")
    if st.button("Run real speech test (synthetic)",key="dl_test_speech"):
        stage="speech synthesis"
        try:
            with st.spinner("Actual CPU synthesis and Whisper inference; initial model download may take time."):
                p=subprocess.run(["espeak-ng","-v","en","-s","140","--stdout","Silver Kite"],capture_output=True,timeout=12,check=True)
                stage="audio conversion"
                # ffmpeg pipe WAV length can be unbounded; use raw PCM and a correct wave header instead.
                r=subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-i","pipe:0","-ac","1","-ar","16000","-f","s16le","pipe:1"],input=p.stdout,capture_output=True,timeout=12,check=True)
                import wave
                buf=io.BytesIO()
                with wave.open(buf,"wb") as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(r.stdout)
                stage="model load"
                model=load_whisper()
                stage="speech inference"
                heard=core.transcribe(buf.getvalue(),model,"en")
            st.audio(buf.getvalue(),format="audio/wav");st.code(heard)
            if " ".join(heard.lower().strip(".!?").split())=="silver kite":st.success("Actual synthetic speech round trip matched.")
            else:st.warning("Voice inference ran; transcription differed. Manual confirmation remains necessary.")
        except Exception as error:
            st.warning("Voice test could not complete at "+stage+" ("+type(error).__name__+"). No voice accuracy claim.")
            if isinstance(error,TypeError):
                # This diagnostic uses only fixed synthetic data; avoid any paths or credentials.
                msg=str(error)
                if "/" not in msg and "\\\\" not in msg and len(msg)<180:st.caption("Synthetic diagnostic: "+msg)
            if stage in ("model load","speech inference"):
                st.audio(buf.getvalue(),format="audio/wav");st.caption("Actual synthetic English speech synthesis completed; transcription is not verified.")
st.caption("DawaLens · Educational private prototype. No clinical assessment, automatic treatment guidance, or permanent storage by the app.")
