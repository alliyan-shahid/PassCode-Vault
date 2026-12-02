"""Compact sidebar with clear navigation and grouped vault actions."""
from .runtime import ctk
from .theme import APP_NAME, TEXT, MUTED, ACCENT, LINE
from .icons import icon
from .branding import brand_mark


class Sidebar(ctk.CTkFrame):
    def __init__(self, app):
        super().__init__(app, width=230, fg_color='#111824', corner_radius=0)
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        brand = ctk.CTkFrame(self, fg_color='transparent')
        brand.grid(row=0, column=0, sticky='ew', padx=22, pady=(28, 24))
        ctk.CTkLabel(brand, text='', image=ctk.CTkImage(brand_mark(), size=(42,42))).pack(side='left', padx=(0,12))
        ctk.CTkLabel(brand, text=APP_NAME.replace(' ', '\n', 1), justify='left', anchor='w',
            text_color=TEXT, font=('Segoe UI',18,'bold')).pack(side='left')
        ctk.CTkFrame(self, height=1, fg_color=LINE).grid(row=1,column=0,sticky='ew',padx=22,pady=(0,20))
        navigation=ctk.CTkFrame(self,fg_color='transparent')
        navigation.grid(row=2,column=0,sticky='ew',padx=12)
        self.items={}
        for name,glyph in (('All logins','grid'),('Reused passwords','key')):
            row=ctk.CTkFrame(navigation,fg_color='transparent',corner_radius=10,height=48)
            row.pack(fill='x',pady=4)
            row.grid_columnconfigure(1,weight=1)
            bar=ctk.CTkFrame(row,width=3,height=22,corner_radius=2,fg_color='#111824')
            bar.grid(row=0,column=0,padx=(0,4))
            btn=ctk.CTkButton(row,text=name,image=icon(glyph,MUTED,17),anchor='w',
                fg_color='transparent',hover_color='#243a37',text_color=MUTED,
                font=('Segoe UI',12),height=46,width=0,corner_radius=8,border_spacing=8,
                command=lambda n=name: app.set_filter(n))
            btn.grid(row=0,column=1,sticky='ew')
            self.items[name]=(row,bar,btn,glyph)
        footer=ctk.CTkFrame(self,fg_color='transparent')
        footer.grid(row=4,column=0,sticky='ew',padx=16,pady=(12,24))
        ctk.CTkFrame(footer,height=1,fg_color=LINE).pack(fill='x',pady=(0,14))
        settings=app.button(footer,'Vault password',app.change_password,image=icon('key',MUTED,17))
        settings.configure(fg_color='transparent',text_color=MUTED,anchor='w',font=('Segoe UI',12),hover_color='#1e2b3c')
        settings.pack(fill='x',pady=(0,10))
        reset=app.button(footer,'Reset vault',app.reset_vault,image=icon('reset','#ca909a',17))
        reset.configure(fg_color='transparent',text_color='#ca909a',anchor='w',
            font=('Segoe UI',12),hover_color='#2d202b')
        reset.pack(fill='x',pady=(0,10))
        lock=app.button(footer,'Lock vault',app.lock,image=icon('lock',MUTED,17))
        lock.configure(fg_color='transparent',text_color=MUTED,border_width=0,
            anchor='w',font=('Segoe UI',12),hover_color='#1e2b3c')
        lock.pack(fill='x')

    def set_active(self,selected):
        for name,(row,bar,btn,glyph) in self.items.items():
            active=name==selected
            row.configure(fg_color='#203b34' if active else 'transparent')
            bar.configure(fg_color=ACCENT if active else '#111824')
            btn.configure(text_color=ACCENT if active else MUTED,
                image=icon(glyph,ACCENT if active else MUTED,17))
