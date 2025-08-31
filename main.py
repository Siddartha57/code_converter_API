from fastapi import FastAPI, UploadFile, Form
from fastapi.responses import FileResponse
import google.generativeai as genai
import tempfile
import os

genai.configure(api_key="AIzaSyBF1tszgBZFOiUazDzhNucFzUB_yzcKp64")

app = FastAPI()

# Function to split code into chunks
def chunk_code(text, max_chars=3000):
    """Split large code into smaller chunks."""
    return [text[i:i+max_chars] for i in range(0, len(text), max_chars)]

@app.post("/translate")
async def translate_code(file: UploadFile, target_lang: str = Form(...)):
    code = await file.read()
    code_text = code.decode("utf-8")

    # strict prompt -> only clean translated code
    prompt_template = (
        "Translate the following C code into {lang}. "
        "Return ONLY the translated code, no explanations, no comments, no markdown formatting.\n\n{code}"
    )

    translated_chunks = []
    chunks = chunk_code(code_text)

    for chunk in chunks:
        prompt = prompt_template.format(lang=target_lang, code=chunk)

        try:
            model = genai.GenerativeModel("gemini-1.5-pro")
            response = model.generate_content(prompt)
        except Exception:
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(prompt)

        translated_chunks.append(response.text.strip())

    # Join all translated parts together
    full_translation = "\n".join(translated_chunks)

    # Decide file extension based on target language
    ext_map = {
        "python": ".py",
        "java": ".java",
        "cpp": ".cpp",
        "c++": ".cpp",
        "javascript": ".js",
        "c#": ".cs"
    }
    file_ext = ext_map.get(target_lang.lower(), ".txt")

    # Save translation to a temporary file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=file_ext, mode="w", encoding="utf-8")
    temp_file.write(full_translation)
    temp_file.close()

    # Return file as downloadable response
    return FileResponse(
        path=temp_file.name,
        filename=f"translated_code{file_ext}",
        media_type="application/octet-stream"
    )
