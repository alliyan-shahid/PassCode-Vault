"""LoginList: focused UI behavior and layout."""
from collections import Counter
from tkinter import messagebox
from .theme import SEARCH_DELAY_MS
from .login_card import LoginCard
from .theme import TEXT

class LoginList:
    def schedule_search(self):
        if self.search_job:
            self.after_cancel(self.search_job)
        self.search_job = self.after(SEARCH_DELAY_MS, self._search_due)

    def _search_due(self):
        self.search_job = None
        self.apply_search()

    def apply_search(self):
        if self.search_job:
            self.after_cancel(self.search_job)
        self.search_job = None
        self.render_logins()

    def set_filter(self, name):
        self.filter_mode = name
        self.render_logins()

    def refresh(self):
        self.records = self.vault.entries()
        self.records_by_id = {entry['id']: entry for entry in self.records}
        self.password_counts = Counter(entry['password'] for entry in self.records)
        self.search_index = {entry['id']: (entry['website'] + ' ' + entry['username']).casefold() for entry in self.records}
        self.render_logins()

    def render_logins(self):
        self.login_list.stop_scrolling()
        counts = self.password_counts
        reused = sum(counts[e['password']] > 1 for e in self.records)
        self.stat_values[0].configure(text=str(len(self.records)))
        self.stat_values[1].configure(text=str(reused), text_color='#f2c78b' if reused else TEXT)
        self.sidebar.set_active(self.filter_mode)
        query = self.search.get().strip().casefold()
        entries = [e for e in self.records if query in self.search_index[e['id']] and (self.filter_mode != 'Reused passwords' or counts[e['password']] > 1)]
        for child in self.login_list.winfo_children():
            child.destroy()
        self.login_rows = {}
        self.count_label.configure(text=f'{len(entries)} logins  /  {self.filter_mode}')
        if not entries:
            self.label(self.login_list, 'No logins here yet' if not self.records else 'No matching logins', 18).pack(pady=(65, 8))
        for e in entries:
            selected = self.selected_id == e['id']
            row = LoginCard(self.login_list, self, e, selected)
            self.login_rows[e['id']] = row
            row.pack(fill='x', padx=3, pady=5)
        # Settle the new row heights before resetting the viewport. Otherwise
        # a search can leave the canvas scrolled beyond its shortened content.
        self.login_list.update_idletasks()
        canvas = self.login_list._parent_canvas
        canvas.configure(scrollregion=canvas.bbox('all'))
        canvas.yview_moveto(0)
        canvas.update_idletasks()
        self.login_list.capture_wheel_events()

    def select_login(self, entry_id):
        if self.selected_id == entry_id:
            return
        if not self.confirm_editor_change():
            return
        self.load_login(entry_id)

    def load_login(self, entry_id):
        entry = self.records_by_id.get(entry_id)
        if entry is None:
            return
        previous_id = self.selected_id
        self.selected_id = entry_id
        for field, key in ((self.website, 'website'), (self.username, 'username'), (self.password, 'password'), (self.notes, 'notes')):
            field.delete(0, 'end')
            field.insert(0, entry[key])
        self.set_password_visibility(self.password, False)
        self.editor_title.configure(text='Edit login')
        self.delete_button.configure(state='normal')
        self.editor_snapshot = self.editor_values()
        self.editor_form.scroll_to_top()
        self.website.focus_set()
        self.status.configure(text='Last updated: ' + entry['updated'] + ' UTC')
        self.update_selection(previous_id)

    def update_selection(self, previous_id):
        for entry_id in {previous_id, self.selected_id}:
            row = getattr(self, 'login_rows', {}).get(entry_id)
            if row is not None:
                selected = entry_id == self.selected_id
                row.configure(fg_color='#233a39' if selected else '#1b2434',
                              border_color='#4f8c78' if selected else '#263146')

    def editor_values(self):
        return tuple(field.get() for field in (self.website, self.username, self.password, self.notes))

    def confirm_editor_change(self):
        snapshot = getattr(self, 'editor_snapshot', None)
        if not self.unlocked or snapshot is None or snapshot == self.editor_values():
            return True
        decision = messagebox.askyesnocancel('Unsaved changes',
            'Save changes before continuing?\nYes: save. No: discard. Cancel: keep editing.', parent=self)
        if not self.unlocked or decision is None:
            return False
        return self.save_entry() if decision else True

    def new_entry(self, force=False):
        if not force and not self.confirm_editor_change():
            return
        previous_id = self.selected_id
        self.selected_id = None
        for field in (self.website, self.username, self.password, self.notes):
            field.delete(0, 'end')
        self.set_password_visibility(self.password, False)
        self.editor_title.configure(text='New login')
        self.delete_button.configure(state='disabled')
        self.editor_snapshot = self.editor_values()
        self.editor_form.scroll_to_top()
        self.website.focus_set()
        self.update_selection(previous_id)

