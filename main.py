
import customtkinter as ctk

class App(ctk.CTk):

    TAB_PHOTO_NAME: str = 'Foto'
    """Nome della tab di gestione delle foto"""

    TAB_VIDEO_NAME: str = 'Video'
    """Nome della tab di gestione dei video"""

    def __init__(self):
        super().__init__()


# Crea l'istanza e avvia il loop principale
if __name__ == "__main__":
    app = App()
    app.mainloop()