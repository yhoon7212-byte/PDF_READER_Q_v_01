# pdf_ingest_test

import os
import tkinter as tk
from tkinter import filedialog, ttk, scrolledtext, messagebox
from logic.ingest_pipeline import pdf_to_problems

RULES_PATH_DEFAULT = os.path.join("rules", "rules.yaml")

class PDFIngestTestApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF 추출 테스트")
        self.root.geometry("1200x700")

        topbar = tk.Frame(root)
        topbar.pack(fill="x", padx=8, pady=6)

        tk.Button(topbar, text="📄 PDF 선택 후 추출", command=self.on_pick_pdf).pack(side="left")
        tk.Label(topbar, text="  규칙 파일: ").pack(side="left")
        self.rules_entry = tk.Entry(topbar, width=50)
        self.rules_entry.pack(side="left")
        self.rules_entry.insert(0, RULES_PATH_DEFAULT)

        body = tk.PanedWindow(root, sashrelief="raised", sashwidth=6)
        body.pack(fill="both", expand=True)

        # 좌: 리스트
        left = tk.Frame(body)
        body.add(left, minsize=400)
        cols = ("idx","year","round","session","number","content_preview")
        self.tree = ttk.Treeview(left, columns=cols, show="headings", height=25)
        headers = [("idx","#"),("year","년도"),("round","회차"),("session","교시"),
                   ("number","문제 번호"),("content_preview","내용 미리보기")]
        for key, name in headers:
            self.tree.heading(key, text=name)
            self.tree.column(key, width=90 if key!="content_preview" else 420, anchor="w")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # 우: 상세
        right = tk.Frame(body)
        body.add(right, minsize=600)

        tk.Label(right, text="[문제 본문]").pack(anchor="w", padx=6, pady=4)
        self.content_txt = scrolledtext.ScrolledText(right, height=10, wrap="word")
        self.content_txt.pack(fill="x", padx=6)

        tk.Label(right, text="[세부 문항 1~10]").pack(anchor="w", padx=6, pady=6)

        self.detail_frames = []
        self.detail_texts = []
        for i in range(10):
            fr = tk.Frame(right)
            fr.pack(fill="x", padx=6, pady=2)
            tk.Label(fr, text=f"{i+1})", width=3, anchor="e").pack(side="left")
            txt = tk.Text(fr, height=2, wrap="word")
            txt.pack(side="left", fill="x", expand=True)
            txt.config(state="disabled")
            self.detail_frames.append(fr)
            self.detail_texts.append(txt)

        self.problems = []

    def on_pick_pdf(self):
        pdf_path = filedialog.askopenfilename(filetypes=[("PDF Files","*.pdf")], title="PDF 선택")
        if not pdf_path:
            return
        rules_path = self.rules_entry.get().strip() or RULES_PATH_DEFAULT
        if not os.path.exists(rules_path):
            messagebox.showerror("규칙 파일 없음", f"규칙 파일을 찾을 수 없습니다:\n{rules_path}")
            return
        try:
            self.problems = pdf_to_problems(pdf_path, rules_path)
            self.refresh_tree()
            messagebox.showinfo("완료", f"총 {len(self.problems)}개 문제를 추출했습니다.")
        except Exception as e:
            messagebox.showerror("오류", str(e))

    def refresh_tree(self):
        self.tree.delete(*self.tree.get_children())
        for i, p in enumerate(self.problems, start=1):
            preview = (p.content or "").replace("\n"," ")[:80]
            self.tree.insert("", "end", values=(i, p.year, p.round, p.session, p.number, preview))

    def on_select(self, event):
        sel = self.tree.focus()
        if not sel: return
        idx = self.tree.index(sel)
        if idx < 0 or idx >= len(self.problems): return
        p = self.problems[idx]

        self.content_txt.config(state="normal")
        self.content_txt.delete("1.0", tk.END)
        self.content_txt.insert("1.0", p.content or "")
        self.content_txt.config(state="disabled")

        details = (p.detail_items or "").splitlines()
        # 10개 보장
        details += [""] * (10 - len(details))
        for i, txt in enumerate(self.detail_texts):
            txt.config(state="normal")
            txt.delete("1.0", tk.END)
            txt.insert("1.0", details[i] or "")
            txt.config(state="disabled")

if __name__ == "__main__":
    root = tk.Tk()
    app = PDFIngestTestApp(root)
    root.mainloop()
