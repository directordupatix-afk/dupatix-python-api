"""Native Tkinter approval dialog, never browser-facing. No token PIN persistence."""
import hashlib

class NativeApprovalUI:
    def __init__(self, pairing_manager, approval_manager):
        self.pairings = pairing_manager
        self.approvals = approval_manager

    def display_pairing_code(self):
        import tkinter as tk
        from tkinter import ttk
        code = self.pairings.issue_code()
        root = tk.Tk()
        root.title('DUPATIX USB DSC - Pairing')
        root.geometry('480x230')
        root.resizable(False, False)
        approved = {'value': False}
        ttk.Label(root, text='Pair this local application only with www.dupatix.com').pack(pady=12)
        ttk.Label(root, text='Pairing code (expires in 120 seconds):').pack()
        entry = ttk.Entry(root, width=48)
        entry.insert(0, code)
        entry.configure(state='readonly')
        entry.pack(pady=8)
        def approve():
            approved['value'] = self.pairings.native_approve()
            root.destroy()
        ttk.Button(root, text='Approve pairing', command=approve).pack(pady=8)
        ttk.Button(root, text='Cancel', command=root.destroy).pack()
        root.mainloop()
        if not approved['value']:
            self.pairings.pending = None
        return approved['value']

    def approve_document(self, request_id, file_name, digest, certificate_subject):
        import tkinter as tk
        from tkinter import ttk
        # Display only trusted metadata; approval is bound to digest and certificate.
        root = tk.Tk()
        root.title('DUPATIX USB DSC - Approve document')
        root.geometry('560x300')
        root.resizable(False, False)
        decision = {'approved': False}
        for label, value in [('Document', file_name), ('SHA-256', digest), ('Certificate', certificate_subject)]:
            ttk.Label(root, text=f'{label}: {value[:90]}', wraplength=510).pack(pady=8)
        def approve():
            decision['approved'] = self.approvals.native_approve(request_id)
            root.destroy()
        ttk.Button(root, text='Approve this exact PDF', command=approve).pack(pady=12)
        ttk.Button(root, text='Cancel', command=root.destroy).pack()
        root.mainloop()
        return decision['approved']
