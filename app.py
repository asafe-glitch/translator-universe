import json
import os
import re
from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_from_directory

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DATA_FILE = BASE_DIR / "dicionario.json"

DEFAULT_WORDS = [
    {
        "id": "saudade",
        "term": "Saudade",
        "category": "intraduzivel",
        "region": "Brasil • Lusofonia",
        "phonetic": "/sawˈda.dʒi/",
        "literal": "Não possui palavra única equivalente na maioria dos idiomas.",
        "cultural": "Mistura de afeto, memória e falta de alguém, de um lugar ou de um momento vivido.",
        "clarity": "Significa sentir muita falta de alguém ou de algo bom que já passou.",
        "dialogue": "“Bateu uma saudade danada da resenha lá na praça.”",
        "equivalent": "EN: Deep nostalgic longing • ES: Añoranza profunda",
        "sceneText": "“Quando olhei as fotos antigas, bateu aquela <span class='px-2 py-0.5 rounded-lg bg-tuRed text-white font-bold mx-0.5'>saudade</span> que não cabe numa palavra só.”",
        "sceneName": "Cena: Reencontro após viagem"
    },
    {
        "id": "oxente",
        "term": "Oxente",
        "category": "regionalismo",
        "region": "Nordeste do Brasil",
        "phonetic": "/oˈʃẽ.tʃi/",
        "literal": "Derivada histórica de 'ó gente'.",
        "cultural": "Reação rápida de espanto, surpresa, incredulidade ou estranhamento leve.",
        "clarity": "Significa 'nossa!', 'como assim?!' ou 'caramba!'.",
        "dialogue": "“Oxente, tu já terminou o protótipo todo hoje?”",
        "equivalent": "EN: Whoa! / Say what?! • ES: ¡¿Cómo así?!",
        "sceneText": "“<span class='px-2 py-0.5 rounded-lg bg-tuRed text-white font-bold mx-0.5'>Oxente</span>, você já rodou o código inteiro sem dar erro?”",
        "sceneName": "Cena: Bancada de projeto"
    },
    {
        "id": "cafune",
        "term": "Cafuné",
        "category": "intraduzivel",
        "region": "Brasil (Origem Kimbundu)",
        "phonetic": "/ka.fuˈnɛ/",
        "literal": "Sem tradução literal em uma palavra.",
        "cultural": "Gesto de carinho ao passar os dedos suavemente na cabeça ou nos cabelos de alguém.",
        "clarity": "Significa fazer carinho leve passando os dedos na cabeça de alguém.",
        "dialogue": "“Depois da apresentação da banca, só queria um cafuné.”",
        "equivalent": "EN: Gently running fingers through someone’s hair",
        "sceneText": "“Cheguei cansado da rua e ganhei um <span class='px-2 py-0.5 rounded-lg bg-tuRed text-white font-bold mx-0.5'>cafuné</span> pra relaxar.”",
        "sceneName": "Cena: Fim de dia em casa"
    },
    {
        "id": "migue",
        "term": "Migué",
        "category": "giria",
        "region": "Gíria Urbana Nacional",
        "phonetic": "/miˈɡɛ/",
        "literal": "Sem tradução literal.",
        "cultural": "Desculpa inventada na hora, enrolação ou saída esperta para evitar um compromisso.",
        "clarity": "Significa inventar uma desculpa ou enrolar alguém.",
        "dialogue": "“Ele deu um migué dizendo que perdeu a hora.”",
        "equivalent": "EN: Lame excuse / Bluffing • ES: Excusa / Cuento",
        "sceneText": "“Não cai nesse <span class='px-2 py-0.5 rounded-lg bg-tuRed text-white font-bold mx-0.5'>migué</span>, ele só não queria ir mesmo.”",
        "sceneName": "Cena: Papo na saída do trabalho"
    },
    {
        "id": "perrengue",
        "term": "Perrengue",
        "category": "giria",
        "region": "Brasil • Uso Cotidiano",
        "phonetic": "/peˈʁẽ.ɡi/",
        "literal": "Sem tradução literal exata.",
        "cultural": "Situação apertada, imprevisto chato ou dificuldade temporária superada com jogo de cintura.",
        "clarity": "Significa um apuro ou situação difícil do dia a dia.",
        "dialogue": "“Pegamos chuva forte sem guarda-chuva, foi um perrengue.”",
        "equivalent": "EN: Rough patch / Tight spot • ES: Apuro / Aprieto",
        "sceneText": "“Quase perdemos o prazo, mas seguramos o <span class='px-2 py-0.5 rounded-lg bg-tuRed text-white font-bold mx-0.5'>perrengue</span> juntos.”",
        "sceneName": "Cena: Correria na cidade"
    }
]


def load_words():
    if not DATA_FILE.exists():
        save_words(DEFAULT_WORDS)
        return list(DEFAULT_WORDS)
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else list(DEFAULT_WORDS)
    except Exception:
        return list(DEFAULT_WORDS)


def save_words(words):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, indent=2)


def generate_with_ai_or_heuristic(term: str, region: str, category: str) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        try:
            from google import genai

            client = genai.Client(api_key=api_key)
            prompt = (
                "Responda APENAS com um JSON válido (sem markdown) contendo as chaves: "
                "phonetic, literal, cultural, clarity, dialogue, equivalent. "
                f"Analise a expressão '{term}' (região/origem: '{region}', categoria: '{category}') "
                "para um dicionário cultural e de acessibilidade."
            )
            resp = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
            )
            raw = (resp.text or "").strip()
            raw = re.sub(r"^```json\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
            parsed = json.loads(raw)
            return {
                "phonetic": str(parsed.get("phonetic") or f"/{term.lower()}/"),
                "literal": str(parsed.get("literal") or f"Uso coloquial de '{term}'."),
                "cultural": str(parsed.get("cultural") or f"Expressão '{term}' usada em conversa cotidiana."),
                "clarity": str(parsed.get("clarity") or f"Significado direto de '{term}' na conversa."),
                "dialogue": str(parsed.get("dialogue") or f"“Na conversa de hoje entrou ‘{term}’.”"),
                "equivalent": str(parsed.get("equivalent") or "Equivalência contextual em outros idiomas"),
            }
        except Exception:
            pass

    clean = term.strip()
    return {
        "phonetic": f"/{clean.lower().replace(' ', '-')}/",
        "literal": f"Tradução literal direta de '{clean}' nem sempre capta o tom da conversa.",
        "cultural": f"Em '{region}', '{clean}' carrega intenção social, humor ou contexto próprio do diálogo.",
        "clarity": f"Em linguagem simples: '{clean}' quer dizer o que a pessoa quis comunicar na frase.",
        "dialogue": f"“Durante a janela de 2 minutos, surgiu ‘{clean}’ no papo.”",
        "equivalent": "EN: Contextual equivalent • ES: Equivalente en contexto",
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(STATIC_DIR, filename)


@app.route("/api/words", methods=["GET"])
def get_words():
    return jsonify({"words": load_words()})


@app.route("/api/words", methods=["POST"])
def add_word():
    payload = request.get_json(silent=True) or {}
    term = str(payload.get("term") or "").strip()
    region = str(payload.get("region") or "Brasil • Adicionada").strip() or "Brasil • Adicionada"
    category = str(payload.get("category") or "giria").strip()

    if category not in {"regionalismo", "giria", "intraduzivel", "acessibilidade"}:
        category = "giria"

    if not term:
        return jsonify({"error": "Informe uma palavra ou expressão."}), 400

    ai_fields = generate_with_ai_or_heuristic(term, region, category)
    slug = re.sub(r"[^a-z0-9]+", "-", term.lower()).strip("-") or "termo"
    unique_id = f"{slug}-{os.urandom(2).hex()}"

    new_word = {
        "id": unique_id,
        "term": term,
        "category": category,
        "region": region,
        "phonetic": ai_fields["phonetic"],
        "literal": ai_fields["literal"],
        "cultural": ai_fields["cultural"],
        "clarity": ai_fields["clarity"],
        "dialogue": ai_fields["dialogue"],
        "equivalent": ai_fields["equivalent"],
        "sceneText": (
            f"“Na captura de 2 minutos entrou <span class='px-2 py-0.5 rounded-lg bg-tuRed "
            f"text-white font-bold mx-0.5'>{term}</span> e o cartão foi gerado automaticamente.”"
        ),
        "sceneName": f"Cena: {term} ({region})",
    }

    words = load_words()
    words.insert(0, new_word)
    save_words(words)

    return jsonify({"word": new_word, "words": words}), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)