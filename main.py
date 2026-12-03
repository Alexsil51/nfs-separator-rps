import json
import os
import sys
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
from processor import process_pdf


def get_app_dir():
    """Retorna o diretório base da aplicação (executável ou script)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(relative_path):
    """Retorna caminho absoluto de recurso, funcionando em dev e no PyInstaller."""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


# Paleta de Cores Comandatuba
COR_AZUL_ESCURO = "#004780"
COR_AZUL_MUITO_ESCURO = "#1E3558"
COR_VERDE_COMANDATUBA = "#005A31"
COR_DOURADO = "#B38F5C"
COR_FUNDO_CLARO = "#F3F7FA"
COR_SUCESSO = "#28a745"


class App(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()

        self.title("Separador PDF HTNE - Padrão RPS (3.RPS.NF)")
        self.geometry("1100x750")

        # Configurar Ícone
        try:
            self.iconbitmap(resource_path("app_icon.ico"))
        except Exception:
            pass

        # Configurações de tema
        ctk.set_appearance_mode("Light")

        # Centralizar a janela
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"+{x}+{y}")

        self.config_file = os.path.join(get_app_dir(), "config.json")
        self.selected_file = None
        self.last_output_dir = ""
        self.load_config()

        self.setup_ui()

    def setup_ui(self):
        # Configuração do Grid Principal
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- BARRA LATERAL (SIDEBAR) ---
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=COR_AZUL_ESCURO)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(4, weight=1)

        self.logo_label = ctk.CTkLabel(
            self.sidebar_frame,
            text="HTNE\nSeparador RPS",
            font=("Outfit", 24, "bold"),
            text_color="white",
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 40))

        self.btn_restart = ctk.CTkButton(
            self.sidebar_frame,
            text="Reiniciar Sistema",
            fg_color=COR_VERDE_COMANDATUBA,
            text_color="white",
            hover_color=COR_AZUL_MUITO_ESCURO,
            anchor="w",
            font=("Inter", 14, "bold"),
            command=self.reset_system,
            height=40,
        )
        self.btn_restart.grid(row=1, column=0, padx=20, pady=10, sticky="ew")

        # --- CONTEÚDO PRINCIPAL ---
        self.main_content = ctk.CTkFrame(self, fg_color=COR_FUNDO_CLARO)
        self.main_content.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        self.main_content.grid_columnconfigure(0, weight=1)
        self.main_content.grid_rowconfigure(4, weight=1)

        self.content_inner = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.content_inner.pack(padx=40, pady=40, expand=True, fill="both")

        # Header
        self.title_label = ctk.CTkLabel(
            self.content_inner,
            text="Processamento de Notas Fiscais (Padrão 3.RPS.NF)",
            font=("Inter", 26, "bold"),
            text_color=COR_AZUL_MUITO_ESCURO,
        )
        self.title_label.pack(anchor="w", pady=(0, 30))

        # 1. ÁREA DE DRAG AND DROP
        self.drop_frame = ctk.CTkFrame(
            self.content_inner,
            height=250,
            border_width=2,
            border_color=COR_DOURADO,
            fg_color="white",
        )
        self.drop_frame.pack(fill="x", pady=10)
        self.drop_frame.grid_propagate(False)

        self.label_drop = ctk.CTkLabel(
            self.drop_frame,
            text="📁\nArraste o arquivo PDF aqui ou clique para selecionar",
            font=("Inter", 18),
            justify="center",
            text_color=COR_AZUL_MUITO_ESCURO,
        )
        self.label_drop.pack(expand=True)

        self.drop_frame.drop_target_register(DND_FILES)
        self.drop_frame.dnd_bind("<<Drop>>", self.handle_drop)
        self.drop_frame.bind("<Button-1>", lambda e: self.select_file())
        self.label_drop.bind("<Button-1>", lambda e: self.select_file())

        # 2. SELEÇÃO DE DESTINO
        self.dest_frame = ctk.CTkFrame(
            self.content_inner,
            fg_color="white",
            corner_radius=10,
            border_width=1,
            border_color="#DDDDDD",
        )
        self.dest_frame.pack(fill="x", pady=20)

        self.dest_inner = ctk.CTkFrame(self.dest_frame, fg_color="transparent")
        self.dest_inner.pack(padx=25, pady=20, fill="x")

        self.label_dest = ctk.CTkLabel(
            self.dest_inner,
            text="Pasta de Destino (SharePoint/OneDrive)",
            font=("Inter", 13, "bold"),
            text_color=COR_AZUL_MUITO_ESCURO,
        )
        self.label_dest.pack(anchor="w")

        self.entry_dest = ctk.CTkEntry(
            self.dest_inner,
            placeholder_text="Selecione a pasta sincronizada...",
            height=45,
            border_width=1,
            fg_color=COR_FUNDO_CLARO,
            text_color=COR_AZUL_MUITO_ESCURO,
        )
        self.entry_dest.pack(side="left", padx=(0, 10), pady=(10, 0), expand=True, fill="x")
        self.entry_dest.insert(0, self.last_output_dir)

        self.btn_browse = ctk.CTkButton(
            self.dest_inner,
            text="Procurar",
            width=120,
            height=45,
            fg_color=COR_AZUL_ESCURO,
            hover_color=COR_AZUL_MUITO_ESCURO,
            command=self.browse_dest,
        )
        self.btn_browse.pack(side="left", pady=(10, 0))

        # 3. CONTROLES E PROGRESSO
        self.control_frame = ctk.CTkFrame(self.content_inner, fg_color="transparent")
        self.control_frame.pack(fill="x", pady=10)

        self.btn_process = ctk.CTkButton(
            self.control_frame,
            text="INICIAR SEPARAÇÃO",
            command=self.start_processing,
            state="disabled",
            fg_color=COR_VERDE_COMANDATUBA,
            hover_color="#004d2a",
            font=("Inter", 14, "bold"),
            height=55,
            width=280,
        )
        self.btn_process.pack(side="left")

        self.progress_container = ctk.CTkFrame(self.control_frame, fg_color="transparent")
        self.progress_container.pack(side="left", expand=True, fill="x", padx=(40, 0))

        self.progress_label = ctk.CTkLabel(
            self.progress_container,
            text="Aguardando PDF...",
            font=("Inter", 12),
            text_color=COR_AZUL_MUITO_ESCURO,
        )
        self.progress_label.pack(anchor="w")

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_container,
            height=14,
            progress_color=COR_VERDE_COMANDATUBA,
        )
        self.progress_bar.pack(expand=True, fill="x", pady=(8, 0))
        self.progress_bar.set(0)

        # 4. LOGS
        self.log_container = ctk.CTkFrame(
            self.content_inner,
            fg_color="white",
            corner_radius=10,
            border_width=1,
            border_color="#DDDDDD",
        )
        self.log_container.pack(expand=True, fill="both", pady=(20, 0))

        self.log_header = ctk.CTkLabel(
            self.log_container,
            text="Histórico de Processamento",
            font=("Inter", 11, "bold"),
            text_color="#777777",
        )
        self.log_header.pack(anchor="w", padx=20, pady=(15, 0))

        self.log_text = ctk.CTkTextbox(
            self.log_container,
            state="disabled",
            font=("Consolas", 12),
            fg_color="transparent",
            text_color=COR_AZUL_MUITO_ESCURO,
        )
        self.log_text.pack(expand=True, fill="both", padx=15, pady=10)

    def load_config(self):
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    path = data.get("last_output_dir", "")
                    if path and os.path.exists(path):
                        self.last_output_dir = path
                    else:
                        self.last_output_dir = ""
            else:
                self.last_output_dir = ""
        except Exception:
            self.last_output_dir = ""

    def save_config(self):
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump({"last_output_dir": self.entry_dest.get()}, f, indent=4)
        except Exception:
            pass

    def handle_drop(self, event):
        file_path = event.data.strip("{}")
        if file_path.lower().endswith(".pdf"):
            self.set_selected_file(file_path)
        else:
            messagebox.showwarning("Formato Inválido", "Por favor, solte um arquivo PDF válido.")

    def select_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("Arquivos PDF", "*.pdf")])
        if file_path:
            self.set_selected_file(file_path)

    def set_selected_file(self, path):
        self.selected_file = path
        filename = os.path.basename(path)
        self.label_drop.configure(
            text=f"✅ PDF PRONTO\n{filename}",
            text_color=COR_VERDE_COMANDATUBA,
        )
        self.progress_label.configure(text="Pronto para iniciar separação")
        self.btn_process.configure(state="normal")
        self.log(f"Arquivo selecionado: {filename}")

    def browse_dest(self):
        folder = filedialog.askdirectory()
        if folder:
            self.entry_dest.delete(0, "end")
            self.entry_dest.insert(0, folder)
            self.save_config()

    def reset_system(self):
        self.selected_file = None
        self.label_drop.configure(
            text="📁\nArraste o arquivo PDF aqui ou clique para selecionar",
            text_color=COR_AZUL_MUITO_ESCURO,
        )
        self.progress_label.configure(text="Aguardando PDF...")
        self.progress_bar.set(0)
        self.btn_process.configure(state="disabled")
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self.log("Sistema reiniciado. Aguardando novo arquivo.")

    def log(self, message):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"> {message}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def log_threadsafe(self, message):
        self.after(0, self.log, message)

    def update_progress(self, val):
        self.progress_bar.set(val)
        percent = int(val * 100)
        self.progress_label.configure(text=f"Separando: {percent}% concluído")

    def update_progress_threadsafe(self, val):
        self.after(0, self.update_progress, val)

    def start_processing(self):
        dest = self.entry_dest.get()
        if not dest:
            messagebox.showerror("Erro", "Por favor, selecione a pasta de destino.")
            return

        if not self.selected_file or not os.path.exists(self.selected_file):
            messagebox.showerror("Erro", "Por favor, selecione um arquivo PDF válido.")
            return

        self.save_config()
        self.btn_process.configure(state="disabled", text="EM ANDAMENTO...", fg_color="#666666")
        self.btn_browse.configure(state="disabled")

        thread = threading.Thread(target=self.run_process, args=(self.selected_file, dest), name="Worker")
        thread.daemon = True
        thread.start()

    def run_process(self, pdf, dest):
        success, msg = process_pdf(
            pdf,
            dest,
            progress_callback=self.update_progress_threadsafe,
            log_callback=self.log_threadsafe,
        )
        self.after(0, self._on_process_finished, success, msg)

    def _on_process_finished(self, success, msg):
        if success:
            self.log("FINALIZADO: Todas as notas foram salvas com sucesso.")
            self.progress_label.configure(text="Processo concluído!")
            messagebox.showinfo("Sucesso", "Todas as notas foram separadas e nomeadas corretamente.")
        else:
            self.log(f"ERRO: {msg}")
            messagebox.showerror("Erro", msg)

        self.btn_process.configure(state="normal", text="INICIAR SEPARAÇÃO", fg_color=COR_VERDE_COMANDATUBA)
        self.btn_browse.configure(state="normal")


if __name__ == "__main__":
    app = App()
    app.mainloop()
