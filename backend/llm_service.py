"""
LLM Service - Integration with OpenAI API and local LLMs
Contains exact prompts for content extraction, question generation, and grading
"""
import os
import json
from typing import Dict, List, Any
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class LLMService:
    """Service for all LLM interactions with exact prompts"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4")
        
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        
        self.client = OpenAI(api_key=self.api_key)
    
    def extract_content_summary(self, pdf_text: str) -> Dict[str, Any]:
        """
        Extract and synthesize content from PDF text.
        PROMPT 1: Content Analysis
        
        Args:
            pdf_text: Raw text extracted from PDF
            
        Returns:
            Dictionary with tema_principal, conceptos_clave, puntos_evaluables
        """
        # Limit text if too long (to avoid token limits)
        max_chars = 12000
        if len(pdf_text) > max_chars:
            pdf_text = pdf_text[:max_chars] + "\n...[contenido truncado]"
        
        prompt = f"""Analiza el siguiente contenido extraído de un PDF educativo y proporciona un resumen estructurado del tema principal, conceptos clave y puntos importantes que se deberían evaluar.

CONTENIDO:
{pdf_text}

Responde en formato JSON:
{{
  "tema_principal": "descripción del tema",
  "conceptos_clave": ["concepto1", "concepto2", ...],
  "puntos_evaluables": ["punto1", "punto2", ...]
}}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Eres un asistente educativo experto en análisis de contenido académico. Responde SOLO con JSON válido."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            raise Exception(f"Error extracting content summary: {str(e)}")
    
    def generate_questions(self, pdf_content: str) -> List[Dict[str, Any]]:
        """
        Generate exactly 5 questions from PDF content.
        PROMPT 2: Question Generation
        
        Args:
            pdf_content: Full text content from PDF
            
        Returns:
            List of 5 questions with all required fields
        """
        # Limit content to avoid token limits
        max_chars = 10000
        if len(pdf_content) > max_chars:
            pdf_content = pdf_content[:max_chars] + "\n...[contenido truncado]"
        
        prompt = f"""Eres un profesor experto. Genera exactamente 5 preguntas de evaluación basadas en el siguiente contenido. Incluye una mezcla de preguntas de selección múltiple (3) y abiertas (2).

CONTENIDO DEL TEMA:
{pdf_content}

REQUISITOS:
- Exactamente 5 preguntas
- 3 de selección múltiple con 4 opciones cada una
- 2 preguntas abiertas
- Cada pregunta debe tener respuesta correcta y explicación
- Cubrir diferentes aspectos del tema

Responde ÚNICAMENTE con JSON válido en este formato:
{{
  "questions": [
    {{
      "id": 1,
      "text": "enunciado de la pregunta",
      "type": "multiple_choice",
      "options": ["opción A", "opción B", "opción C", "opción D"],
      "correct_answer": "opción correcta completa",
      "explanation": "explicación de por qué es correcta"
    }},
    {{
      "id": 2,
      "text": "pregunta abierta",
      "type": "open",
      "options": null,
      "correct_answer": "respuesta modelo esperada",
      "explanation": "puntos clave que debe incluir la respuesta"
    }}
  ]
}}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Eres un profesor experto creando evaluaciones educativas. Responde SOLO con JSON válido."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            questions = result.get("questions", [])
            
            # Validate we got exactly 5 questions
            if len(questions) != 5:
                raise ValueError(f"Expected 5 questions, got {len(questions)}")
            
            return questions
            
        except Exception as e:
            raise Exception(f"Error generating questions: {str(e)}")
    
    def grade_answers(self, questions: List[Dict], student_answers: List[Dict]) -> Dict[str, Any]:
        """
        Grade student answers and provide feedback.
        PROMPT 3: Grading and Feedback
        
        Args:
            questions: List of questions with correct answers
            student_answers: List of student's answers
            
        Returns:
            Dictionary with scores and feedback
        """
        # Prepare data for prompt
        questions_json = json.dumps(questions, ensure_ascii=False, indent=2)
        student_answers_json = json.dumps(student_answers, ensure_ascii=False, indent=2)
        
        prompt = f"""Eres un profesor experto evaluando las respuestas de un estudiante. Califica cada respuesta y proporciona retroalimentación constructiva.

PREGUNTAS Y RESPUESTAS CORRECTAS:
{questions_json}

RESPUESTAS DEL ESTUDIANTE:
{student_answers_json}

INSTRUCCIONES:
- Para preguntas de selección múltiple: 1 punto si es correcta, 0 si no
- Para preguntas abiertas: califica de 0 a 1 según qué tan completa sea la respuesta
- Proporciona feedback específico para cada pregunta
- Da un feedback general resaltando fortalezas y áreas de mejora

Responde ÚNICAMENTE con JSON válido:
{{
  "total_score": 4.5,
  "max_score": 5.0,
  "percentage": 90,
  "question_results": [
    {{
      "question_id": 1,
      "student_answer": "respuesta del estudiante",
      "correct_answer": "respuesta correcta",
      "score": 1.0,
      "feedback": "feedback específico"
    }}
  ],
  "general_feedback": "retroalimentación general del desempeño"
}}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Eres un profesor experto evaluando estudiantes. Sé justo pero constructivo. Responde SOLO con JSON válido."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            raise Exception(f"Error grading answers: {str(e)}")


# Alternative: Local LLM Support (Ollama)
class LocalLLMService:
    """
    Alternative LLM service using local models (Ollama).
    Same interface as LLMService.
    """
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3"):
        self.base_url = base_url
        self.model = model
        # Implementation would use requests to call Ollama API
        # Left as exercise - same prompts, different API call
        pass
    
    # Methods would mirror LLMService but call local Ollama endpoint
