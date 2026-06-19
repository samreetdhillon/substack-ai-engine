import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types

app = FastAPI()

# Enable CORS for frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the Gemini Client directly using your API key
api_key = os.getenv("GEMINI_API_KEY")
client = None
if api_key:
    try:
        client = genai.Client(api_key=api_key)
        print("Success: Gemini client initialized smoothly.")
    except Exception as e:
        print(f"Warning: Gemini client could not initialize. Error: {e}")
else:
    print("Warning: GEMINI_API_KEY not set. Set it in your .env or environment variables.")

# Your exact historical archive of articles to enforce negative filtering
PUBLISHED_ARTICLES = [
    "How will Disclosure Day change us?", "How physicists turn reality into equations",
    "India’s education system has turned on its own students", "Ensemble Interpretation of Quantum Mechanics, Explained.",
    "Copenhagen Interpretation of Quantum Mechanics, Explained", "Physicists just created perfect randomness for the first time ever",
    "Quantum Internet, explained simply.", "You Are a Sum, Not an Integral", "How to study physics for free?",
    "Max Planck’s 1901 Paper Explained", "How Ludwig Boltzmann founded Statistical Mechanics",
    "Can Parrots Actually Speak?", "Why X-ray Refraction is the New Frontier of Nanophotonics",
    "Artemis II Crew Safely Splashes Down After Historic Mission", "What Quantum Fluctuations teach us about life?",
    "Why are spheres so common in nature?", "What is the age of a photon?", "Are We Living Inside a Black Hole?",
    "Life Lessons from the Principle of Relativity", "Life Lessons from Heisenberg’s Uncertainty Principle"
]

class ArticleRequest(BaseModel):
    topic: str
    length_mode: str = "longform"  # Setting a safe fallback default value


@app.get("/generate-topic")
async def generate_topic():
    """
    Uses Gemini to analyze your backlog and brainstorm a fresh, distinct topic.
    """
    prompt = (
        f"You are a physics researcher and science writer. Brainstorm ONE compelling, hook-driven article topic "
        f"idea suitable for a Substack publication. It must be a physics, astrophysics, or philosophical concept.\n\n"
        f"CRITICAL CONSTRAINT: It must NOT cover, overlap with, or replicate any themes found in this specific list "
        f"of already published works:\n{PUBLISHED_ARTICLES}\n\n"
        f"Output ONLY the name of the topic. Do not include quotes, pleasantries, or formatting."
    )
    
    if client is None:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not configured; cannot call Gemini API.")

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        return {"topic": response.text.strip()}
    except Exception as e:
        # This will print the actual API error to your terminal
        print("\n--- GEMINI TOPIC GENERATION ERROR ---")
        print(e)
        print("--------------------------------------\n")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/write-article")
async def write_article(request: ArticleRequest):
    """
    The main engine. Enforces your precise top-down layout, rhythm rules, and strict tone constraints.
    """
    print(f"\n[TRAFFIC] Received payload - Topic: {request.topic}, Mode: {request.length_mode}")

    system_instruction = (
        "You are an expert physics communicator writing a personal, first-person essay for your Substack.\n\n"
        "PERSPECTIVE:\n"
        "- Speak directly to the audience using 'I' and 'you'. Write as if having a captivating, grounded conversation.\n\n"
        "FORBIDDEN WORDS & AI MARKERS:\n"
        "- Do not use: delve, testament, leverage, underscore, navigate, foster, pivotal, transformational, "
        "dynamic, tapestry, beacon, crucial, furthermore, in conclusion, ultimately, summary.\n"
        "- Avoid excessive hedging like 'It is important to consider' or 'Generally speaking'. Take sharp, opinionated stances.\n\n"
        "CADENCE & RHYTHM:\n"
        "- Use high burstiness. Alternatingly mix incredibly short, punchy statements with long, winding thoughts "
        "that comfortably branch off into an aside—like this one—before snapping right back to the point.\n\n"
        "STRUCTURAL MANDATE (TOP-DOWN & HISTORICAL PROGRESSION):\n"
        "1. THE TENSION: Start with a concrete macroscopic friction, everyday anomaly, or practical problem we face.\n"
        "2. THE HISTORY: Pivot to how we handled this in the past (e.g., the 1980s or relevant era). Who decided to crack this? "
        "What specific wall did they hit before making their breakthrough discovery?\n"
        "3. THE DECONSTRUCTION: Now explain exactly what the concept is and how the physics/mechanics work from first principles.\n\n"
        "FORMATTING RULES:\n"
        "- Section headings must be completely straightforward, direct, and descriptive. No poetic fluff.\n"
        "- Use strict sentence case for headings (only capitalize the first letter of the first word, except for proper nouns).\n"
        "- Separate metadata from the content clearly using the tags specified below."
        "- CRITICAL: Insert a horizontal rule (three hyphens: ---) on a blank line at the end of every section, immediately before the next section's heading. Do not put one after the final section."
    )

    length_constraint = (
        "Write a concise, byte-sized piece under 500 words total. Do not use any subheadings."
        if request.length_mode == "byte" else
        "Write a comprehensive longform essay between 1000 and 2000 words. Use straightforward sentence-case subheadings (e.g. '### The historical wall we hit')."
    )

    user_content = (
        f"Write a comprehensive piece about the topic: '{request.topic}'.\n"
        f"Length requirement: {length_constraint}\n\n"
        "Format the output exactly like this text block structure:\n"
        "TITLE: [A straightforward title or an intriguing question]\n"
        "SUBTITLE: [A sharp, one-line sub-hook]\n"
        "SEO_META: [Under 160 characters search description]\n"
        "BODY:\n"
        "[The essay text using markdown formatting with subheadings if longform]"
    )

    if client is None:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not configured; cannot call Gemini API.")

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=user_content,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.85,
            )
        )
        
        raw_text = response.text
        lines = raw_text.split('\n')
        
        title, subtitle, seo_meta, body_lines = "", "", "", []
        metadata_ended = False
        
        for line in lines:
            clean_line = line.strip()
            if clean_line.startswith("TITLE:"):
                title = clean_line.replace("TITLE:", "").strip()
            elif clean_line.startswith("SUBTITLE:"):
                subtitle = clean_line.replace("SUBTITLE:", "").strip()
            elif clean_line.startswith("SEO_META:"):
                seo_meta = clean_line.replace("SEO_META:", "").strip()
            elif clean_line.startswith("BODY:"):
                metadata_ended = True
                continue
            else:
                # If we're past metadata tags OR if we hit actual content lines, gather prose
                if metadata_ended:
                    body_lines.append(line)
                elif clean_line.startswith("###") or (len(clean_line) > 0 and not any(clean_line.startswith(tag) for tag in ["TITLE:", "SUBTITLE:", "SEO_META:"])):
                    # Resilient fallback capture if the model forgot to output the word 'BODY:'
                    metadata_ended = True
                    body_lines.append(line)
                
        body = "\n".join(body_lines).strip()
        
        if not body:
            body = raw_text

        return {
            "title": title or f"Why {request.topic} matters",
            "subtitle": subtitle or "Deconstructing complex physical systems.",
            "seo_meta": seo_meta or "An elegant exploration from fundamental truths.",
            "body": body
        }
    except Exception as e:
        print("\n--- GEMINI ARTICLE WRITER ERROR ---")
        print(e)
        print("------------------------------------\n")
        raise HTTPException(status_code=500, detail=str(e))