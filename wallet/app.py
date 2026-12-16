import sys
import os
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QInputDialog, QFileDialog, QMessageBox, QTableWidget, QTableWidgetItem, QHeaderView, QTabWidget)
from wallet.service import WalletService
from common.monetary import format_amount

ROOT = Path(__file__).resolve().parents[1]

def money(n):
    return ('-' if n < 0 else '') + format_amount(abs(n)) + ' EC'

class Window(QMainWindow):
    def __init__(self, service):
        super().__init__(); self.service=service; self.worker=None
        self.setWindowTitle('E-Coin | Network Wallet'); self.resize(960,640); self.setMinimumSize(760,520)
        root=QWidget(); self.setCentralWidget(root); layout=QVBoxLayout(root); layout.setContentsMargins(32,24,32,24); layout.setSpacing(12)
        title=QLabel('e.coin   /   Wallet'); title.setObjectName('brand'); layout.addWidget(title)
        self.status=QLabel('REMOTE NODE • Wallet locked'); layout.addWidget(self.status)
        bar=QHBoxLayout(); layout.addLayout(bar)
        for name, action in [('Create wallet',self.create),('Unlock wallet',self.unlock),('Lock',self.lock),('Backup',self.backup)]:
            b=QPushButton(name); b.clicked.connect(action); bar.addWidget(b)
        self.tabs=QTabWidget(); layout.addWidget(self.tabs)
        overview=QWidget(); v=QVBoxLayout(overview); self.tabs.addTab(overview,'Overview')
        cards=QHBoxLayout(); v.addLayout(cards); self.values=[]
        for label in ['Confirmed balance','Available to spend','Immature rewards','Pending net change']:
            panel=QWidget(); panel.setObjectName('panel'); p=QVBoxLayout(panel); p.setContentsMargins(10,12,10,12); p.addWidget(QLabel(label)); value=QLabel('—'); value.setObjectName('amount' if not self.values else 'secondaryAmount'); p.addWidget(value); self.values.append(value); cards.addWidget(panel)
        v.addWidget(QLabel('Your receiving address')); self.address=QLineEdit(); self.address.setReadOnly(True); v.addWidget(self.address)
        copy=QPushButton('Copy address'); copy.clicked.connect(lambda: QApplication.clipboard().setText(self.address.text())); v.addWidget(copy)
        v.addWidget(QLabel('Recent activity')); self.table=QTableWidget(0,4); self.table.setHorizontalHeaderLabels(['Status','Type','Net amount','Transaction ID']); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); self.table.horizontalHeader().setSectionResizeMode(3,QHeaderView.ResizeMode.Stretch); self.table.verticalHeader().hide(); self.table.setShowGrid(False); self.table.setAlternatingRowColors(True); self.table.verticalHeader().setDefaultSectionSize(38); self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers); v.addWidget(self.table)
        send=QWidget(); s=QVBoxLayout(send); self.tabs.addTab(send,'Send')
        self.recipient=QLineEdit(); self.amount=QLineEdit(); self.fee=QLineEdit('0.01')
        for label,field in [('Recipient address',self.recipient),('Amount (EC)',self.amount),('Network fee (EC)',self.fee)]: s.addWidget(QLabel(label)); s.addWidget(field)
        b=QPushButton('Review and send'); b.clicked.connect(self.send); s.addWidget(b); s.addStretch()
        refresh=QPushButton('Refresh'); refresh.clicked.connect(self.refresh); bar.addWidget(refresh)
        self.timer=QTimer(self); self.timer.timeout.connect(self.refresh); self.timer.start(5000)
        self.refresh()
    def password(self, new=False):
        p,ok=QInputDialog.getText(self,'Wallet password','Password',QLineEdit.EchoMode.Password)
        if not ok: return None
        if new:
            q,ok=QInputDialog.getText(self,'Confirm password','Repeat password',QLineEdit.EchoMode.Password)
            if not ok: return None
            if p!=q: raise ValueError('Passwords do not match')
        return p
    def file(self, save):
        folder=ROOT/'wallets'; folder.mkdir(mode=0o700,exist_ok=True)
        method=QFileDialog.getSaveFileName if save else QFileDialog.getOpenFileName
        path = method(self,'Encrypted wallet',str(folder),'PEM wallets (*.pem);;All files (*)' if save else 'All files (*);;PEM wallets (*.pem)')[0]
        if save and path and not path.lower().endswith('.pem'): path += '.pem'
        return path
    def perform(self, fn):
        try: fn(); self.refresh()
        except Exception as exc: QMessageBox.warning(self,'E-Coin',str(exc))
    def create(self):
        def action():
            folder=ROOT/'wallets'; folder.mkdir(mode=0o700,exist_ok=True)
            name,ok=QInputDialog.getText(self,'New wallet','Wallet name')
            if not ok: return
            name=name.strip()
            if name.lower().endswith('.pem'): name=name[:-4]
            if not name or not all(c.isalnum() or c in '-_ ' for c in name): raise ValueError('Use letters, numbers, spaces, hyphens or underscores')
            path=folder/(name+'.pem')
            if path.exists(): raise ValueError('A wallet with that name already exists')
            if (p:=self.password(True)) is not None: self.service.create(path,p)
        self.perform(action)
    def unlock(self):
        def action():
            folder=ROOT/'wallets'; folder.mkdir(mode=0o700,exist_ok=True)
            names=sorted(p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink() and not p.name.startswith('.'))
            choice,ok=QInputDialog.getItem(self,'Unlock wallet','Choose your wallet',names+['Browse other files…'],0,False)
            if not ok: return
            path=self.file(False) if choice=='Browse other files…' else folder/choice
            if path and (p:=self.password()) is not None: self.service.unlock(path,p)
        self.perform(action)
    def lock(self): self.service.lock(); self.refresh()
    def backup(self):
        def action():
            path=self.file(True)
            if path and (p:=self.password(True)) is not None: self.service.backup(path,p)
        self.perform(action)
    def send(self):
        def action():
            if QMessageBox.question(self,'Confirm payment',f'Send {self.amount.text()} EC to\n{self.recipient.text()}\nFee: {self.fee.text()} EC?')==QMessageBox.StandardButton.Yes:
                txid=self.service.send(self.recipient.text().strip(),self.amount.text(),self.fee.text()); QMessageBox.information(self,'Pending transaction',txid); self.amount.clear()
        self.perform(action)
    def refresh(self):
        self.address.setText(self.service.address() if self.service.wallet else '')
        try:
            d = self.service.snapshot() if self.service.wallet else self.service.client.info()
            self.status.setText(f'REMOTE NODE • Height {d["height"]} • {d["mempool_count"]} pending • '+('Unlocked' if self.service.wallet else 'Locked'))
            values = [d[k] for k in ('confirmed','available','immature','pending_net')] if self.service.wallet else [None]*4
            rows = d['history'] if self.service.wallet else []
        except Exception as exc:
            self.status.setText('OFFLINE / SYNC ERROR • '+str(exc))
            values = [None]*4; rows = []
        for label,value in zip(self.values,values): label.setText(money(value) if value is not None else '—')
        self.table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,value in enumerate(row): self.table.setItem(i,j,QTableWidgetItem(money(value) if j==2 else str(value)))

def main():
    app=QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet("""
        QWidget { background: #111111; color: #f5f5f5; font-family: sans-serif; font-size: 13px; }
        QLabel#brand { font-size: 28px; font-weight: 700; color: #facc15; }
        QWidget#panel { border-bottom: 1px solid #333333; }
        QLabel#amount { font-size: 24px; font-weight: 700; color: #facc15; }
        QLabel#secondaryAmount { font-size: 17px; font-weight: 600; }
        QPushButton { background: #202020; border: 1px solid #333333; border-radius: 2px; padding: 9px 16px; }
        QPushButton:hover { background: #292929; border-color: #facc15; }
        QPushButton:pressed { background: #383838; }
        QPushButton:focus { border-color: #facc15; }
        QComboBox { background: #202020; border: 1px solid #333333; padding: 8px; }
        QComboBox QAbstractItemView { background: #171717; selection-background-color: #facc15; selection-color: #111111; }
        QPushButton:disabled { color: #777777; }
        QLineEdit { background: #171717; border: 1px solid #333333; border-radius: 2px; padding: 9px; selection-background-color: #facc15; selection-color: #111111; }
        QLineEdit:focus { border-color: #facc15; }
        QTableWidget { background: #171717; alternate-background-color: #1c1c1c; border: 1px solid #333333; selection-background-color: #facc15; selection-color: #111111; }
        QHeaderView::section { background: #202020; padding: 9px; border: 0; border-bottom: 1px solid #333333; text-align: left; }
        QTabBar::tab { background: transparent; padding: 10px 22px; border-bottom: 2px solid transparent; }
        QTabBar::tab:selected { color: #facc15; border-bottom: 2px solid #facc15; font-weight: 600; }
        QTabWidget::pane { border: 0; border-top: 1px solid #333333; }
    """)
    try: window=Window(WalletService(os.environ.get('ECOIN_NODE_URL','http://127.0.0.1:8000')))
    except Exception as exc: QMessageBox.critical(None,'Cannot configure wallet',str(exc)); return 1
    window.show(); return app.exec()
