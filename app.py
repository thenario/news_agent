import gradio as gr

from src.ui.app import CARD_CSS, demo

if __name__ == "__main__":
    demo.launch(css=CARD_CSS, theme=gr.themes.Soft())

