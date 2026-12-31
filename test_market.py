import unittest
import app

class Market(unittest.TestCase):
    def setUp(self):
        self.db=app.sqlite3.connect(':memory:')
        self.db.row_factory=app.sqlite3.Row
        self.addCleanup(self.db.close)
        with self.db:
            app.init(self.db)

    def stock(self):
        return self.db.execute('SELECT stock FROM products WHERE id=1').fetchone()[0]

    def test_stock(self):
        start=self.stock()
        for path,delta in [('/receive',3),('/sale',-2)]:
            with self.db:
                app.change(self.db,path,{'items':{'1':abs(delta)}})
            start+=delta
            self.assertEqual(start,self.stock())

    def test_rollback(self):
        start=self.stock()
        for n in [0,-1,2.5,999]:
            with self.assertRaises(ValueError), self.db:
                app.change(self.db,'/sale',{'items':{'1':1,'7':n}})
            self.assertEqual(self.stock(),start)
            self.assertEqual(self.db.execute('SELECT COUNT(*) FROM orders').fetchone()[0],7)

    def test_password_length(self):
        for size in (7,129):
            with self.assertRaises(ValueError):
                app.password_set(self.db,'admin','a'*size)
        for size in (8,128):
            app.password_set(self.db,'admin','a'*size)
