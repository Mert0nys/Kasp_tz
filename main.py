from fastapi import FastAPI, UploadFile, File
from collections import defaultdict
import pandas as pd
from fastapi.responses import StreamingResponse
import uvicorn
import re

app = FastAPI()

class WordService:
    def __init__(self):
        self.word_forms = defaultdict(lambda: [0, []])

    def normal_word(self, word: str) -> str:
        clean_word = re.sub(r'[^\w\s-]', '', word)
        clean_word = clean_word.strip('-')
        return clean_word.lower()

    def process(self, line: str):
        if not line or not line.strip():
            return
        words = line.split()
        word_count = defaultdict(int)
        
        for word in words:
            normal_word = self.normal_word(word)
            if normal_word and len(normal_word) > 0:
                word_count[normal_word] += 1

        for word, count in word_count.items():
            self.word_forms[word][0] += count
            self.word_forms[word][1].append(count)


@app.post("/public/report/export")
async def export_report(file: UploadFile = File(...)):
    service = WordService()
    content = await file.read()
    text = None
    encodings_to_try = ['utf-8', 'cp1251', 'windows-1251', 'koi8-r', 'latin-1']
    
    for encoding in encodings_to_try:
        try:
            text = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    lines = text.splitlines()
    line_number = 0
    processed_lines = 0
    
    for line in lines:
        line_number += 1
        if line.strip():
            service.process(line)
            processed_lines += 1

    data = {
        "Словоформа": [],
        "Общее количество": [],
        "Количество в строках": []
    }
    sorted_words = sorted(service.word_forms.items(), key=lambda x: x[1][0], reverse=True)
    
    for word, (total_count, line_counts) in sorted_words:
        data["Словоформа"].append(word)
        data["Общее количество"].append(total_count)
        data["Количество в строках"].append(", ".join(map(str, line_counts)))
    output_file = "word_report.xlsx"
    df = pd.DataFrame(data)
    df.to_excel(output_file, index=False, engine='openpyxl')
    
    return StreamingResponse(
        open(output_file, mode="rb"),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={output_file}"}
    )

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)