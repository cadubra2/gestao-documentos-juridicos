from google import genai
from google.genai import types
from .config import GEMINI_API_KEY, MODELO_GEMINI

client = genai.Client(api_key=GEMINI_API_KEY)

PROMPT = """Você é um analista jurídico especializado. Analise o documento abaixo e retorne UM JSON com exatamente duas chaves:
- "tema": string com a categoria (Trabalhista, Penal, Civil, Tributário, Empresarial, Família, Consumidor, Regulatório, Administrativo, Outro)
- "resumo": string com resumo estruturado contendo: partes envolvidas, objeto da ação, principais argumentos, conclusão

Documento:
--- INÍCIO DO TEXTO ---
{texto}
--- FIM DO TEXTO ---
JSON:"""

FALLBACK_TEMA = "Sem_Classificacao"
FALLBACK_RESUMO = "Não foi possível classificar este documento automaticamente. A cota da API foi excedida ou ocorreu um erro na comunicação com o serviço de IA. Por favor, classifique manualmente."


def classificar_documento(texto: str) -> dict:
    try:
        texto = texto[:30000]
        response = client.models.generate_content(
            model=MODELO_GEMINI,
            contents=PROMPT.format(texto=texto),
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            ),
        )
        import json
        return json.loads(response.text)

    except Exception as e:
        erro_msg = str(e)
        if "quota" in erro_msg.lower() or "resource_exhausted" in erro_msg.lower():
            erro_msg = "Cota da API excedida. Tente novamente mais tarde."
        elif "api_key" in erro_msg.lower() or "unauthorized" in erro_msg.lower():
            erro_msg = "Chave de API inválida. Verifique sua chave Gemini."
        return {
            "tema": FALLBACK_TEMA,
            "resumo": f"{FALLBACK_RESUMO}\n\nDetalhes do erro: {erro_msg}",
            "erro": erro_msg,
        }
