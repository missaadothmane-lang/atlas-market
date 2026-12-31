from playwright.sync_api import sync_playwright,expect
import os,secrets
password=secrets.token_urlsafe(20)
cash=secrets.token_urlsafe(20)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    for w in (390,1280):
        p=browser.new_page(viewport={'width':w,'height':850})
        p.on('pageerror',lambda e:print(e))
        p.set_default_timeout(3500)
        p.goto('http://127.0.0.1:3091')
        def click(t):
            p.get_by_role('button',name=t,exact=True).click()
        def fill(k,v):
            p.locator('[name='+k+']').fill(str(v))
        assert p.request.get('http://127.0.0.1:3091/api').status==401
        fill('password',password)
        if w==390:
            fill('confirm',password)
            click('Créer mon compte')
        else:
            click('Se connecter')
        expect(p.locator('.bar')).to_have_count(7)
        for label,count in [('Jour',24),('Année',12),('Mois',None),('Semaine',7)]:
            click(label)
            if count:
                expect(p.locator('.bar')).to_have_count(count)
            else:
                assert 28<=p.locator('.bar').count()<=31
        click('Accès')
        fill('password',cash)
        fill('confirm',cash)
        click('Valider')
        expect(p.locator('dialog')).not_to_be_visible()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        click('Fournisseurs')
        click('＋ Fournisseur')
        fill('name','Grossiste '+str(w))
        fill('phone','0600000000')
        click('Valider')
        expect(p.get_by_text('Grossiste '+str(w))).to_be_visible()
        click('Stock')
        click('＋ Produit')
        name='Farine '+str(w)
        for k,v in dict(name=name,category='Test',cost=9,price=12,stock=1,minimum=2).items():
            fill(k,v)
        click('Valider')
        row=p.locator('tr').filter(has_text=name)
        row.get_by_role('button').click()
        fill('qty',4)
        click('Valider')
        expect(p.locator('dialog')).to_contain_text('36,00')
        click('Fermer')
        click('Caisse')
        p.locator('.cards button').filter(has_text=name).click()
        click('Encaisser')
        expect(p.locator('dialog')).to_contain_text('12,00')
        p.pdf(path='atlas-ticket.pdf')
        click('Fermer')
        p.reload()
        click('Stock')
        expect(row.locator('td').nth(5)).to_have_text('4')
        click('Vue générale')
        click('Jour')
        amount=p.locator('section b').first.inner_text()
        click('‹')
        click('Aujourd’hui')
        expect(p.locator('section b').first).to_have_text(amount)
        click('Déconnexion')
        p.locator('select[name=user]').select_option('caisse')
        fill('password',cash)
        click('Se connecter')
        expect(p.locator('#cart')).to_be_visible()
        assert p.request.post('http://127.0.0.1:3091/product',data={'name':'X'}).status==403
        data=p.request.get('http://127.0.0.1:3091/api').json()
        assert 'cost' not in data['products'][0] and not data['suppliers']
        click('Déconnexion')
        expect(p.locator('form')).to_be_visible()
        print(w,'OK')
    browser.close()
