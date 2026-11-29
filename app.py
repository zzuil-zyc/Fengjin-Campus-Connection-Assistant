"""Windows campus Wi-Fi assistant. Credentials are entered only on this PC."""
import sys
import threading
import random
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

import credentials
import portal
import wifi


def run_connection(account, password, operator, log):
    if not wifi.ensure_connected(log):
        raise RuntimeError('无法确认校园网 Wi-Fi 已连接')
    return portal.login(account, password, operator, log)


def resource_path(name):
    """Locate packaged artwork both in source and PyInstaller builds."""
    base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    return base / 'assets' / name


class CampusApp:
    def __init__(self, root):
        self.root = root
        root.title('校园网连接助手')
        root.configure(bg='#fbf0f2')
        root.resizable(False, False)
        self.account = tk.StringVar()
        self.operator = tk.StringVar()
        self.password = tk.StringVar()
        self.remember = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value='请输入账号、运营商和密码。')
        self._build_ui()
        try:
            saved = credentials.load()
            if saved:
                self.account.set(saved['account'])
                self.operator.set(saved['operator'])
                self.password.set(saved['password'])
                self.remember.set(True)
                self.status.set('已读取本机加密保存的信息。')
        except Exception:
            self.status.set('无法读取本机保存的信息，请重新输入或清除。')

    def _build_ui(self):
        pink = '#fbf0f2'
        card = '#fffdfb'
        ink = '#4b2934'
        muted = '#876d77'
        wine = '#8f294e'
        mint = '#d9f3ef'
        font = 'Microsoft YaHei UI'

        style = ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('Campus.TCombobox', fieldbackground='#ffffff', background='#f5e6e9',
                        foreground=ink, bordercolor='#ead4da', lightcolor='#ead4da',
                        darkcolor='#ead4da', arrowcolor=wine, padding=7)
        style.map('Campus.TCombobox', fieldbackground=[('readonly', '#ffffff')],
                  bordercolor=[('focus', '#cf8b9e')])

        outer = tk.Frame(self.root, bg=pink, padx=28, pady=22)
        outer.pack(fill='both', expand=True)
        outer.columnconfigure(0, weight=1)

        hero = tk.Frame(outer, bg=pink)
        hero.grid(row=0, column=0, sticky='ew', pady=(0, 14))
        hero.columnconfigure(0, weight=1)
        intro = tk.Frame(hero, bg=pink)
        intro.grid(row=0, column=0, sticky='w', padx=(2, 18))
        tk.Label(intro, text='CAMPUS  ·  CONNECT', bg=pink, fg='#a9667d',
                 font=(font, 9, 'bold')).pack(anchor='w', pady=(0, 9))
        tk.Label(intro, text='校园网连接助手', bg=pink, fg=ink,
                 font=(font, 21, 'bold')).pack(anchor='w')
        tk.Label(intro, text='轻轻一点，连接校园的每一天。', bg=pink, fg=muted,
                 font=(font, 10)).pack(anchor='w', pady=(7, 13))
        tk.Label(intro, text='●  zzuli-student', bg=mint, fg='#326c6d',
                 font=(font, 9, 'bold'), padx=11, pady=5).pack(anchor='w')

        try:
            artwork = sorted(resource_path('fengjin.png').parent.glob('art-*.png'))
            chosen = random.choice(artwork) if artwork else resource_path('fengjin.png')
            self._art_full = tk.PhotoImage(file=str(chosen))
            self._art = self._art_full if artwork else self._art_full.subsample(4, 4)
            self.root.iconphoto(True, self._art_full)
            tk.Label(hero, image=self._art, bg=pink, borderwidth=0).grid(row=0, column=1, sticky='e')
        except tk.TclError:
            tk.Label(hero, text='✦', bg=pink, fg='#c97992', font=(font, 34)).grid(row=0, column=1, padx=40)

        panel = tk.Frame(outer, bg=card, padx=23, pady=19,
                         highlightthickness=1, highlightbackground='#f0dfe3')
        panel.grid(row=1, column=0, sticky='ew')
        panel.columnconfigure(0, weight=1)
        tk.Label(panel, text='连接信息', bg=card, fg=ink, font=(font, 13, 'bold')).grid(row=0, column=0, sticky='w')
        tk.Label(panel, text='填写校园网账号，选择对应运营商', bg=card, fg=muted,
                 font=(font, 9)).grid(row=1, column=0, sticky='w', pady=(3, 12))

        fields = tk.Frame(panel, bg=card)
        fields.grid(row=2, column=0, sticky='ew')
        fields.columnconfigure(1, weight=1)
        for row, label in enumerate(('学号', '运营商', '密码')):
            tk.Label(fields, text=label, bg=card, fg=ink, width=7, anchor='w',
                     font=(font, 10, 'bold')).grid(row=row, column=0, sticky='w', pady=6)
        entry_style = dict(font=(font, 10), relief='flat', bg='#ffffff', fg=ink,
                           insertbackground=wine, highlightthickness=1,
                           highlightbackground='#ead4da', highlightcolor='#cf8b9e',
                           width=34)
        account_entry = tk.Entry(fields, textvariable=self.account, **entry_style)
        account_entry.grid(row=0, column=1, sticky='ew', ipady=7, pady=5)
        operator_entry = ttk.Combobox(fields, textvariable=self.operator, width=32,
                                     values=('校园网', '中国移动', '中国联通', '中国电信'),
                                     font=(font, 10), style='Campus.TCombobox')
        operator_entry.grid(row=1, column=1, sticky='ew', pady=5, ipady=2)
        password_entry = tk.Entry(fields, textvariable=self.password, show='•', **entry_style)
        password_entry.grid(row=2, column=1, sticky='ew', ipady=7, pady=5)
        tk.Label(panel, text='运营商名称须与网页登录页面的选项一致，也可手动输入。',
                 bg=card, fg=muted, font=(font, 9), wraplength=435, justify='left').grid(
                     row=3, column=0, sticky='w', pady=(5, 8))
        tk.Checkbutton(panel, text='在此 Windows 用户下加密保存账号和密码',
                       variable=self.remember, bg=card, fg=ink, activebackground=card,
                       activeforeground=ink, selectcolor='#ffffff', anchor='w',
                       font=(font, 9), highlightthickness=0).grid(row=4, column=0, sticky='w')

        buttons = tk.Frame(panel, bg=card)
        buttons.grid(row=5, column=0, sticky='ew', pady=(15, 0))
        self.connect_button = tk.Button(buttons, text='一键连接校园网', command=self.connect,
                                        bg=wine, fg='#ffffff', activebackground='#a34465',
                                        activeforeground='#ffffff', disabledforeground='#f2cad6',
                                        relief='flat', font=(font, 10, 'bold'),
                                        padx=25, pady=8, cursor='hand2')
        self.connect_button.pack(side='left', padx=(0, 12))
        self.clear_button = tk.Button(buttons, text='清除保存的信息', command=self.clear_saved,
                                      bg='#f6e9ec', fg=wine, activebackground='#efdbe0',
                                      activeforeground=wine, disabledforeground='#b9a5ac',
                                      relief='flat', font=(font, 9), padx=15, pady=9, cursor='hand2')
        self.clear_button.pack(side='left')

        status_box = tk.Frame(outer, bg='#e5f5f1', padx=14, pady=11)
        status_box.grid(row=2, column=0, sticky='ew', pady=(12, 0))
        tk.Label(status_box, text='连接状态', bg='#e5f5f1', fg='#397876',
                 font=(font, 9, 'bold')).pack(side='left', anchor='n', padx=(0, 12))
        tk.Label(status_box, textvariable=self.status, bg='#e5f5f1', fg='#416866',
                 wraplength=400, justify='left', anchor='w', font=(font, 9)).pack(side='left', fill='x', expand=True)
        tk.Label(outer, text='请确认网页认证完成后，再尝试上网。', bg=pink, fg='#a18990',
                 font=(font, 8)).grid(row=3, column=0, sticky='w', padx=2, pady=(10, 0))

    def clear_saved(self):
        try:
            credentials.clear()
        except OSError:
            messagebox.showerror('清除失败', '无法删除本机保存的信息。')
            return
        self.account.set('')
        self.operator.set('')
        self.password.set('')
        self.remember.set(False)
        self.status.set('已清除保存的信息。')

    def connect(self):
        account = self.account.get().strip()
        operator = self.operator.get().strip()
        password = self.password.get()
        if not account or not operator or not password:
            messagebox.showwarning('请填写完整', '请填写学号、运营商和密码。')
            return
        if self.remember.get():
            try:
                credentials.save({'account': account, 'operator': operator, 'password': password})
            except Exception:
                messagebox.showerror('保存失败', '无法加密保存信息。请取消勾选后重试。')
                return
        else:
            try:
                credentials.clear()
            except OSError:
                messagebox.showerror('清除失败', '无法删除先前保存的信息，请检查文件权限后重试。')
                return
        self.connect_button.config(state='disabled')
        self.clear_button.config(state='disabled')
        self.status.set('正在连接校园网 Wi-Fi……')
        threading.Thread(target=self._worker, args=(account, password, operator), daemon=True).start()

    def _set_status(self, message):
        try:
            self.root.after(0, self.status.set, message)
        except RuntimeError:
            pass

    def _worker(self, account, password, operator):
        try:
            result = run_connection(account, password, operator, self._set_status)
            status = result.get('status')
            if status == 'submitted':
                message = '已提交登录。请查看浏览器结果或尝试上网，确认是否认证成功。'
            else:
                message = result.get('message', '未能自动登录，请手动操作。')
        except wifi.WifiError as exc:
            message = str(exc)
        except Exception:
            message = '连接过程出现错误，请确认 Wi-Fi 和网络状态后重试。'
        self._set_status(message)
        try:
            self.root.after(0, lambda: (self.connect_button.config(state='normal'), self.clear_button.config(state='normal')))
        except RuntimeError:
            pass


if __name__ == '__main__':
    main = tk.Tk()
    CampusApp(main)
    main.mainloop()
