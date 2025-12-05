"""
Flet Frontend Application
Complete UI with 3 screens: Upload PDF, Take Exam, View Results
"""
import flet as ft
import httpx
import os
from pathlib import Path
from typing import List, Dict, Optional

# Backend API configuration
API_BASE_URL = "http://127.0.0.1:8000/api"


class EvaluationApp:
    """Main application class managing all screens and state"""
    
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Sistema de Evaluación IA"
        self.page.window_width = 800
        self.page.window_height = 900
        self.page.padding = 20
        
        # Application state
        self.current_doc_id: Optional[str] = None
        self.current_exam_id: Optional[str] = None
        self.current_questions: List[Dict] = []
        self.current_answers: Dict[int, str] = {}
        self.current_question_index = 0
        
        # Show initial screen
        self.show_upload_screen()
    
    def show_upload_screen(self):
        """Screen 1: Upload PDF"""
        self.page.controls.clear()
        
        # Title
        title = ft.Text(
            "📄 Sistema de Evaluación IA",
            size=32,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER
        )
        
        subtitle = ft.Text(
            "Paso 1: Cargar Documento PDF",
            size=20,
            text_align=ft.TextAlign.CENTER
        )
        
        # File picker
        self.file_path_text = ft.Text(
            "No se ha seleccionado ningún archivo",
            italic=True,
            color=ft.colors.GREY_700
        )
        
        def on_file_picked(e: ft.FilePickerResultEvent):
            if e.files and len(e.files) > 0:
                file_path = e.files[0].path
                self.file_path_text.value = f"Archivo seleccionado: {os.path.basename(file_path)}"
                self.selected_file_path = file_path
                upload_btn.disabled = False
                self.page.update()
        
        file_picker = ft.FilePicker(on_result=on_file_picked)
        self.page.overlay.append(file_picker)
        
        pick_file_btn = ft.ElevatedButton(
            "📁 Seleccionar PDF",
            icon=ft.icons.UPLOAD_FILE,
            on_click=lambda _: file_picker.pick_files(
                allowed_extensions=["pdf"],
                dialog_title="Seleccionar PDF para evaluar"
            ),
            style=ft.ButtonStyle(
                color=ft.colors.WHITE,
                bgcolor=ft.colors.BLUE_700,
                padding=20,
            )
        )
        
        # Upload button
        self.status_text = ft.Text("", text_align=ft.TextAlign.CENTER)
        self.progress_bar = ft.ProgressBar(visible=False, width=400)
        
        async def upload_pdf(e):
            if not hasattr(self, 'selected_file_path'):
                self.status_text.value = "❌ Por favor selecciona un archivo primero"
                self.status_text.color = ft.colors.RED
                self.page.update()
                return
            
            # Show progress
            upload_btn.disabled = True
            self.progress_bar.visible = True
            self.status_text.value = "⏳ Subiendo y procesando PDF..."
            self.status_text.color = ft.colors.BLUE
            self.page.update()
            
            try:
                # Upload file
                async with httpx.AsyncClient(timeout=60.0) as client:
                    files = {
                        'file': open(self.selected_file_path, 'rb')
                    }
                    response = await client.post(
                        f"{API_BASE_URL}/pdf/upload",
                        files=files
                    )
                    response.raise_for_status()
                    data = response.json()
                
                self.current_doc_id = data['doc_id']
                
                # Update status
                self.status_text.value = f"✅ PDF procesado: {data['page_count']} páginas"
                self.status_text.color = ft.colors.GREEN
                self.page.update()
                
                # Wait a bit then generate questions
                await self.page.run_task(lambda: None, wait_timeout=1.5)
                await self.generate_questions()
                
            except Exception as ex:
                self.status_text.value = f"❌ Error: {str(ex)}"
                self.status_text.color = ft.colors.RED
                upload_btn.disabled = False
                self.progress_bar.visible = False
                self.page.update()
        
        upload_btn = ft.ElevatedButton(
            "Subir y Generar Preguntas",
            icon=ft.icons.SYNC,
            on_click=upload_pdf,
            disabled=True,
            style=ft.ButtonStyle(
                color=ft.colors.WHITE,
                bgcolor=ft.colors.GREEN_700,
                padding=20,
            )
        )
        
        # Layout
        self.page.add(
            ft.Column(
                controls=[
                    title,
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    subtitle,
                    ft.Divider(height=30, color=ft.colors.TRANSPARENT),
                    ft.Container(
                        content=ft.Column(
                            controls=[
                                pick_file_btn,
                                ft.Divider(height=10, color=ft.colors.TRANSPARENT),
                                self.file_path_text,
                            ],
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        border=ft.border.all(2, ft.colors.BLUE_200),
                        border_radius=10,
                        padding=40,
                        alignment=ft.alignment.center,
                    ),
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    upload_btn,
                    ft.Divider(height=10, color=ft.colors.TRANSPARENT),
                    self.progress_bar,
                    self.status_text,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
            )
        )
        
        self.page.update()
    
    async def generate_questions(self):
        """Generate questions from uploaded document"""
        self.status_text.value = "🤖 Generando 5 preguntas con IA..."
        self.status_text.color = ft.colors.BLUE
        self.page.update()
        
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{API_BASE_URL}/questions/generate/{self.current_doc_id}"
                )
                response.raise_for_status()
                data = response.json()
            
            self.current_exam_id = data['exam_id']
            self.current_questions = data['questions']
            
            # Show exam screen
            self.show_exam_screen()
            
        except Exception as ex:
            self.status_text.value = f"❌ Error generando preguntas: {str(ex)}"
            self.status_text.color = ft.colors.RED
            self.page.update()
    
    def show_exam_screen(self):
        """Screen 2: Take Exam"""
        self.page.controls.clear()
        self.current_question_index = 0
        self.current_answers = {}
        
        # Title
        title = ft.Text(
            "📝 Evaluación",
            size=32,
            weight=ft.FontWeight.BOLD
        )
        
        # Question display area
        self.question_text = ft.Text("", size=18, weight=ft.FontWeight.BOLD)
        self.question_counter = ft.Text("", size=14, color=ft.colors.GREY_700)
        
        # Answer input area
        self.answer_area = ft.Column()
        
        # Navigation buttons
        prev_btn = ft.ElevatedButton(
            "← Anterior",
            on_click=lambda _: self.navigate_question(-1),
            disabled=True
        )
        
        next_btn = ft.ElevatedButton(
            "Siguiente →",
            on_click=lambda _: self.navigate_question(1)
        )
        
        self.navigation_buttons = ft.Row(
            controls=[prev_btn, next_btn],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN
        )
        
        # Submit button
        submit_btn = ft.ElevatedButton(
            "Enviar Evaluación",
            icon=ft.icons.CHECK_CIRCLE,
            on_click=self.submit_exam,
            style=ft.ButtonStyle(
                color=ft.colors.WHITE,
                bgcolor=ft.colors.GREEN_700,
                padding=20,
            )
        )
        
        self.submit_status = ft.Text("", text_align=ft.TextAlign.CENTER)
        
        # Layout
        self.page.add(
            ft.Column(
                controls=[
                    title,
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    self.question_counter,
                    ft.Divider(height=10, color=ft.colors.TRANSPARENT),
                    self.question_text,
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    self.answer_area,
                    ft.Divider(height=30, color=ft.colors.TRANSPARENT),
                    self.navigation_buttons,
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    submit_btn,
                    self.submit_status,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                scroll=ft.ScrollMode.AUTO,
            )
        )
        
        # Display first question
        self.display_question()
    
    def display_question(self):
        """Display current question"""
        q = self.current_questions[self.current_question_index]
        
        # Update counter and text
        self.question_counter.value = f"Pregunta {self.current_question_index + 1} de {len(self.current_questions)}"
        self.question_text.value = q['text']
        
        # Clear answer area
        self.answer_area.controls.clear()
        
        # Display answer input based on question type
        if q['type'] == 'multiple_choice':
            # Radio buttons for multiple choice
            def on_option_change(e):
                self.current_answers[q['id']] = e.control.value
            
            radio_group = ft.RadioGroup(
                content=ft.Column([
                    ft.Radio(value=opt, label=opt) 
                    for opt in q.get('options', [])
                ]),
                value=self.current_answers.get(q['id'], None),
                on_change=on_option_change
            )
            self.answer_area.controls.append(radio_group)
            
        else:  # open question
            # Text field for open questions
            def on_text_change(e):
                self.current_answers[q['id']] = e.control.value
            
            text_field = ft.TextField(
                label="Tu respuesta",
                multiline=True,
                min_lines=3,
                max_lines=5,
                value=self.current_answers.get(q['id'], ""),
                on_change=on_text_change,
                width=600
            )
            self.answer_area.controls.append(text_field)
        
        # Update navigation buttons
        prev_btn = self.navigation_buttons.controls[0]
        next_btn = self.navigation_buttons.controls[1]
        
        prev_btn.disabled = (self.current_question_index == 0)
        next_btn.disabled = (self.current_question_index == len(self.current_questions) - 1)
        
        self.page.update()
    
    def navigate_question(self, direction: int):
        """Navigate between questions"""
        new_index = self.current_question_index + direction
        if 0 <= new_index < len(self.current_questions):
            self.current_question_index = new_index
            self.display_question()
    
    async def submit_exam(self, e):
        """Submit exam for grading"""
        # Check all questions answered
        if len(self.current_answers) != len(self.current_questions):
            self.submit_status.value = f"⚠️ Por favor responde todas las preguntas ({len(self.current_answers)}/{len(self.current_questions)})"
            self.submit_status.color = ft.colors.ORANGE
            self.page.update()
            return
        
        # Show loading
        self.submit_status.value = "⏳ Calificando respuestas..."
        self.submit_status.color = ft.colors.BLUE
        self.page.update()
        
        try:
            # Prepare answers
            answers = [
                {"question_id": qid, "answer": ans}
                for qid, ans in self.current_answers.items()
            ]
            
            # Submit to API
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{API_BASE_URL}/exam/submit/{self.current_exam_id}",
                    json={"answers": answers}
                )
                response.raise_for_status()
                result = response.json()
            
            # Show results screen
            self.show_results_screen(result)
            
        except Exception as ex:
            self.submit_status.value = f"❌ Error: {str(ex)}"
            self.submit_status.color = ft.colors.RED
            self.page.update()
    
    def show_results_screen(self, result: Dict):
        """Screen 3: View Results"""
        self.page.controls.clear()
        
        # Title
        title = ft.Text(
            "✅ Resultados de Evaluación",
            size=32,
            weight=ft.FontWeight.BOLD
        )
        
        # Score display
        score = result['score']
        max_score = result['max_score']
        percentage = result['percentage']
        
        score_text = ft.Text(
            f"📊 Calificación: {score:.1f} / {max_score} ({percentage:.0f}%)",
            size=24,
            weight=ft.FontWeight.BOLD,
            color=ft.colors.GREEN if percentage >= 70 else ft.colors.ORANGE
        )
        
        # Progress bar for score
        progress = ft.ProgressBar(
            value=percentage / 100,
            width=600,
            height=20,
            color=ft.colors.GREEN if percentage >= 70 else ft.colors.ORANGE,
            bgcolor=ft.colors.GREY_300
        )
        
        # General feedback
        feedback_title = ft.Text(
            "📝 Retroalimentación General:",
            size=18,
            weight=ft.FontWeight.BOLD
        )
        
        feedback_text = ft.Text(
            result['general_feedback'],
            size=14,
            italic=True
        )
        
        # Detailed results
        details_title = ft.Text(
            "Detalles por pregunta:",
            size=18,
            weight=ft.FontWeight.BOLD
        )
        
        # Question results
        question_results = []
        for qr in result['question_results']:
            is_correct = qr['score'] >= 0.9
            icon = "✓" if is_correct else "✗"
            color = ft.colors.GREEN if is_correct else ft.colors.RED
            
            result_card = ft.Container(
                content=ft.Column([
                    ft.Text(
                        f"{icon} Pregunta {qr['question_id']}: {qr['question_text'][:80]}...",
                        weight=ft.FontWeight.BOLD,
                        color=color
                    ),
                    ft.Text(f"Tu respuesta: {qr['student_answer']}", size=12),
                    ft.Text(f"Respuesta correcta: {qr['correct_answer']}", size=12, color=ft.colors.BLUE),
                    ft.Text(f"Puntuación: {qr['score']:.1f}/1.0", size=12, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Feedback: {qr['feedback']}", size=12, italic=True),
                ]),
                border=ft.border.all(1, color),
                border_radius=5,
                padding=10,
                margin=5,
            )
            question_results.append(result_card)
        
        # New evaluation button
        new_eval_btn = ft.ElevatedButton(
            "Nueva Evaluación",
            icon=ft.icons.REFRESH,
            on_click=lambda _: self.show_upload_screen(),
            style=ft.ButtonStyle(
                color=ft.colors.WHITE,
                bgcolor=ft.colors.BLUE_700,
                padding=20,
            )
        )
        
        # Layout
        self.page.add(
            ft.Column(
                controls=[
                    title,
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    score_text,
                    progress,
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    feedback_title,
                    feedback_text,
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    details_title,
                    *question_results,
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    new_eval_btn,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                scroll=ft.ScrollMode.AUTO,
            )
        )
        
        self.page.update()


def main(page: ft.Page):
    """Main entry point for Flet app"""
    app = EvaluationApp(page)


if __name__ == "__main__":
    # Run the Flet app
    ft.app(target=main)
