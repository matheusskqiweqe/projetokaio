import sqlite3
import pandas as pd
import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class Database:
    def __init__(self):
        self.conn = sqlite3.connect("urbanflow_estoque.db")
        self.cursor = self.conn.cursor()
        self.setup()

    def setup(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT UNIQUE,
                quantidade INTEGER,
                minimo INTEGER DEFAULT 3
            )""")
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS historico (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                produto_id INTEGER,
                tipo TEXT,
                qtd INTEGER,
                data TEXT,
                mes_ref TEXT,
                FOREIGN KEY(produto_id) REFERENCES produtos(id)
            )""")
        self.conn.commit()


class UrbanFlowApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.title("UrbanFlow - Controle de Estoque")
        self.geometry("1000x650")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar Menu
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        ctk.CTkLabel(self.sidebar, text="URBANFLOW",
                     font=("Impact", 28)).pack(pady=30)

        ctk.CTkButton(self.sidebar, text="➕ Movimentação",
                      command=self.tela_principal).pack(pady=10, padx=20)
        ctk.CTkButton(self.sidebar, text="📋 Ver Estoque Atual",
                      command=self.tela_estoque).pack(pady=10, padx=20)
        ctk.CTkButton(self.sidebar, text="🏆 Top Vendidos",
                      command=self.tela_ranking).pack(pady=10, padx=20)
        ctk.CTkButton(self.sidebar, text="📅 Relatório Mensal",
                      command=self.tela_historico).pack(pady=10, padx=20)

        self.container = ctk.CTkFrame(self, corner_radius=15)
        self.container.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        self.tela_principal()

    def limpar_container(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    def tela_principal(self):
        self.limpar_container()
        ctk.CTkLabel(self.container, text="Registrar Entrada ou Venda",
                     font=("Arial", 22, "bold")).pack(pady=20)

        self.ent_nome = ctk.CTkEntry(
            self.container, placeholder_text="Produto (Ex: Blusa Oversized)", width=350, height=40)
        self.ent_nome.pack(pady=10)

        self.ent_qtd = ctk.CTkEntry(
            self.container, placeholder_text="Quantidade", width=350, height=40)
        self.ent_qtd.pack(pady=10)

        btn_box = ctk.CTkFrame(self.container, fg_color="transparent")
        btn_box.pack(pady=20)

        ctk.CTkButton(btn_box, text="Entrada (+)", fg_color="#2ecc71", width=150,
                      command=lambda: self.registrar("entrada")).grid(row=0, column=0, padx=10)
        ctk.CTkButton(btn_box, text="Saída (Venda -)", fg_color="#e74c3c", width=150,
                      command=lambda: self.registrar("saida")).grid(row=0, column=1, padx=10)

        self.msg_alerta = ctk.CTkLabel(
            self.container, text="", font=("Arial", 14, "bold"))
        self.msg_alerta.pack(pady=30)
        self.atualizar_avisos()

    def tela_estoque(self):
        """Nova aba para visualizar todos os itens do estoque"""
        self.limpar_container()
        ctk.CTkLabel(self.container, text="Estoque Atual UrbanFlow",
                     font=("Arial", 22, "bold")).pack(pady=20)

        query = "SELECT nome as PRODUTO, quantidade as QTD FROM produtos ORDER BY nome ASC"
        df = pd.read_sql_query(query, self.db.conn)

        if not df.empty:
            txt_box = ctk.CTkTextbox(
                self.container, width=500, height=400, font=("Courier New", 16))
            txt_box.pack(pady=10)
            # Formatação simples para colunas
            header = f"{'PRODUTO':<30} | {'QTD':<5}\n"
            divider = "-" * 40 + "\n"
            txt_box.insert("0.0", header + divider)

            for _, row in df.iterrows():
                linha = f"{row['PRODUTO']:<30} | {row['QTD']:<5}\n"
                txt_box.insert("end", linha)
            txt_box.configure(state="disabled")  # Bloqueia edição manual
        else:
            ctk.CTkLabel(self.container,
                         text="O estoque está vazio no momento.").pack()

    def registrar(self, tipo):
        nome = self.ent_nome.get().strip().upper()
        try:
            qtd = int(self.ent_qtd.get())
        except:
            messagebox.showerror("Erro", "Quantidade inválida.")
            return

        self.db.cursor.execute(
            "SELECT id, quantidade FROM produtos WHERE nome = ?", (nome,))
        res = self.db.cursor.fetchone()
        agora = datetime.now()

        if tipo == "entrada":
            if not res:
                self.db.cursor.execute(
                    "INSERT INTO produtos (nome, quantidade) VALUES (?,?)", (nome, qtd))
                p_id = self.db.cursor.lastrowid
            else:
                p_id, atual = res
                self.db.cursor.execute(
                    "UPDATE produtos SET quantidade = ? WHERE id = ?", (atual + qtd, p_id))
        else:
            if not res or res[1] < qtd:
                messagebox.showwarning("Aviso", "Estoque insuficiente!")
                return
            p_id, atual = res
            self.db.cursor.execute(
                "UPDATE produtos SET quantidade = ? WHERE id = ?", (atual - qtd, p_id))

        self.db.cursor.execute("INSERT INTO historico (produto_id, tipo, qtd, data, mes_ref) VALUES (?,?,?,?,?)",
                               (p_id, tipo, qtd, agora.strftime("%d/%m/%Y"), agora.strftime("%Y-%m")))
        self.db.conn.commit()
        messagebox.showinfo("Sucesso", "Estoque atualizado!")
        self.tela_principal()

    def atualizar_avisos(self):
        self.db.cursor.execute(
            "SELECT nome FROM produtos WHERE quantidade <= minimo")
        baixos = self.db.cursor.fetchall()
        if baixos:
            nomes = ", ".join([x[0] for x in baixos])
            self.msg_alerta.configure(
                text=f"⚠️ REPOR ESTOQUE: {nomes}", text_color="#f39c12")
        else:
            self.msg_alerta.configure(
                text="✅ Estoque UrbanFlow OK", text_color="#2ecc71")

    def tela_ranking(self):
        self.limpar_container()
        ctk.CTkLabel(self.container, text="🏆 Top 10 Mais Vendidos",
                     font=("Arial", 22, "bold")).pack(pady=20)
        df = pd.read_sql_query("""
            SELECT p.nome, SUM(h.qtd) as total FROM historico h 
            JOIN produtos p ON h.produto_id = p.id 
            WHERE h.tipo = 'saida' GROUP BY p.nome ORDER BY total DESC LIMIT 10
        """, self.db.conn)
        if not df.empty:
            for i, r in df.iterrows():
                ctk.CTkLabel(
                    self.container, text=f"{i+1}º {r['nome']} — {r['total']} un", font=("Arial", 16)).pack()
        else:
            ctk.CTkLabel(self.container, text="Sem vendas ainda.").pack()

    def tela_historico(self):
        self.limpar_container()
        ctk.CTkLabel(self.container, text="📅 Vendas Mensais",
                     font=("Arial", 22, "bold")).pack(pady=20)
        df = pd.read_sql_query("""
            SELECT mes_ref as MES, p.nome as PRODUTO, SUM(h.qtd) as TOTAL 
            FROM historico h JOIN produtos p ON h.produto_id = p.id 
            WHERE h.tipo = 'saida' GROUP BY mes_ref, p.nome ORDER BY mes_ref DESC
        """, self.db.conn)
        if not df.empty:
            txt = ctk.CTkTextbox(self.container, width=500, height=350)
            txt.pack(pady=10)
            txt.insert("0.0", df.to_string(index=False))
        else:
            ctk.CTkLabel(self.container, text="Sem dados.").pack()


if __name__ == "__main__":
    UrbanFlowApp().mainloop()
