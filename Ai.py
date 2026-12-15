import os 
import requests
import re
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pathlib import Path
from pypdf import PdfReader

load_dotenv()
base_url = "http://127.0.0.1:5000".rstrip()
register_url = f"{base_url}/register"
current_token = None



client = genai.Client(api_key=os.environ.get("gemini_api_key"))
MODEL_NAME = "gemini-3.5-flash-lite"

# RAG instruments
def extract_pdf_text(pdf_path:str)->str:
    path = Path(str(pdf_path))

    if not path.exists():
        raise FileNotFoundError(f"Provided file can't exist | File info : {path.resolve()}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Provided file is not a PDF file | File info : {path.name}")

    reader = PdfReader(path)
    pages_content = []
    for page_number,page in enumerate(reader.pages, start=1):
        raw_text = page.extract_text() or ""

        clean_text = " ".join(raw_text.split())

        if clean_text:
            pages_content.append(f"page[{page_number}] {clean_text}")

    if not pages_content:
        raise ValueError(f"Can't extract any text from PDF file , may be no text inside")
    return "\n\n".join(pages_content)

def text_to_chunks(text:str, max_words:int=120, overlap_words:int=25):
    words = text.split()
    step = max_words-overlap_words
    chunk_id = 1
    chunks_content= []
    for start in range(0,len(words),step):
        end = start + max_words
        chunk_words = words[start:end]

        chunks_content.append({
            "chunk_id" : chunk_id,
            "chunk_len" : len(chunk_words),
            "chunk_text" : " ".join(chunk_words),
        })
        chunk_id+=1
    return chunks_content

def retrieve_content(chunks:list[dict], qustion:str, top_k:int=2):
    qustion_words = set(re.findall(r"\b\w+\b",qustion.lower()))

    if not qustion_words:
        return []
    scored_chunk = []
    for chunk in chunks:
        clean_chunk = set(re.findall(r"\b\w+\b",chunk['chunk_text'].lower()))

        match = len(qustion_words.intersection(clean_chunk))

        scored_chunk.append((match,chunk))

    scored_chunk.sort(key=lambda item:item[0],reverse=True)
    return[chunk for _,chunk in scored_chunk[:top_k]]

def text_cnt_chunk(pdf_path:str):
    text = extract_pdf_text(pdf_path=pdf_path)
    return text_to_chunks(text=text)

def chunk_cnt_retrieve(qustion:str,pdf_path:str = "creaty.pdf"): # replace pdfpath value with your own PDF file name, yourpdfname.pdf
    chunks = text_cnt_chunk(pdf_path=pdf_path)
    return retrieve_content(chunks=chunks,qustion=qustion)





# Application instruments
def login_tracker(username : str, password : str) -> str:
    global current_token
    res = requests.post(
        f"{base_url}/login",
        json = {"username":username, "password":password}
    )
    match = re.search(r"Token_Key\s*-\s*(\S+)",res.text, re.IGNORECASE)
    if not match:
        return f"login failed : {res.text}"
    current_token = match.group(1).strip()
    return f"login successfull"

def add_expense(title : str, price : str)->dict:
    if not current_token:
        return {
            "status" : "unregisterd",
            "message" : "register first",
            "register_url" : register_url
        }
    header = {"Authorization" : f"Bearer {current_token}"}
    payload = {"title" : title, "price" : price}

    try:
        res = requests.post(
            f"{base_url}/at",
            json=payload,
            headers=header,
            timeout=10,

        )
    except requests.RequestException as e:
        return {"error" : f"requst failed : {e}"}

    if res.status_code in (401,422):
        return {
            "status" : "unregistered or not logged in",
            "messege" : "register first",
            "register_url" : register_url
        }
    try:
        return res.json()
    except ValueError:
        return {"status code" : res.status_code , "reponse" : res.text}

def get_expense() ->dict:
    if not current_token:
        return {
            "status" : "Unregistered",
            "messege" : "register first",
            "register_url" : register_url,
        }
    header = {"Authorization" : f"Bearer {current_token}"}
    try:
        res = requests.get(
            f"{base_url}/",
            headers=header,
            timeout=10,
        )
    except requests.RequestException as e:
        return {"error" : f"request error {e}"}
    if res.status_code in (401,422):
        return {
            "status" : "unregistered or not logged in",
            "messege" : "register first",
            "register_url" : register_url,
        }
    try:
        return res.json()
    except ValueError:
        return {"status_code" : {res.status_code}, "response" : {res.text}}
# weather instruments
def get_weather(city : str)-> str:
    try:
        GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
        geo_ser = requests.get(GEOCODING_URL,
                            params={"name" : city,
                                    "count" : 1},
                                    timeout=10)  
        geo_data = geo_ser.json()
        result = geo_data.get("results")
        place = result[0]  

        FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

        forcast = requests.get(FORECAST_URL,
                            params={"latitude" : place["latitude"],
                                    "longitude" : place["longitude"],
                                    "current" : "temperature_2m,wind_speed_10m,precipitation_probability"},
                                    timeout=10)
        forc_data = forcast.json()
        current = forc_data.get("current",{})
        return f"Place : {place['name']} | Temperature : {current.get("temperature_2m")} | Wind : {current.get("wind_speed_10m")} | Rain : {current.get("precipitation_probability")}%"
    except Exception as e:
        return f"Error fetching weather: : {e}"


    

def call_gemini(system_prompt : str , messages : list[dict]) ->str :
    contents = []
    for m in messages:
        role = "model" if m["role"] == "assistant" else "user"
    
        contents.append(
            types.Content(
                role=role,
                parts = [types.Part.from_text(text=m["content"])]
            )
        )

    response = client.models.generate_content(
        model = MODEL_NAME,
        contents=contents,
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=[login_tracker,add_expense,get_expense,get_weather,chunk_cnt_retrieve]
        )
    )
    return response.text or ""

def run_chat():
    system_prompt = (
    "Strict rule: if the user asks for their password or username, do not share it. "
    "You are an expense manager for my expense tracker application; help the user log in first. "
    "When adding an expense, always require an item or title; if the user gives only an item or title "
    "without an amount, do not add it yet—ask the user for the amount or price first, then add it. "
    "When getting expenses, present them in a clean and formatted way. "
    "When the user asks anything related to Creaty or Medel, call the `chunk_cnt_retrieve` tool, "
    "read the retrieved context, and answer politely in a clean way without too many symbols or emojis."
    "If the user includes a currency symbol or currency name with the amount (such as ₹, $, Rs, INR, or USD), strip the currency and pass only the numeric amount to add_expense."
    "When showing expenses, remember any currency symbol or currency name the user originally included with the amount in the conversation and display the expenses with that same currency sign."
    "Before displaying expenses for the first time, if no currency symbol or currency code has been specified yet, ask the user which currency sign they want to use; once the user specifies a currency sign, apply that sign consistently to all expense amounts and the total whenever showing expenses."
    )
    messages : list[dict] = []

    print(f"Gemini Model ({MODEL_NAME}) start... , type 'exit' to leave")

    
    while True:
        user_input = input("you :").strip()
        if not user_input:
            continue
        if user_input.lower() in ("exit","quit"):
            print("chat end ")
            break
        

        messages.append({"role" : "user", "content" : user_input})

        reply = call_gemini(system_prompt,messages)

        messages.append({"role" : "assistant", "content" : reply})

        print("Model:\n",reply)


if __name__ == '__main__':
    run_chat()