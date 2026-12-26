# KaraokêBox (Smart TV + Celular)

Sistema de karaokê gratuito para navegador de Smart TV e smartphone, com catálogo atualizado automaticamente a partir de playlists do YouTube.

## Arquivos do projeto
- `index.html`: site completo (detecta automaticamente se está no modo **Smart TV** ou **Celular** pelo link/QR Code).
- `config.js`: onde você cola o seu `firebaseConfig`.
- `playlists.json`: onde você cola os links das playlists públicas do YouTube separadas por gênero.
- `catalogo.json`: catálogo pronto gerado automaticamente pelo robô.
- `scripts/atualizar_catalogo.py` e `.github/workflows/atualizar-karaoke.yml`: robô que atualiza as músicas toda semana (ou quando você clicar em **Run workflow**).

## Passo a passo rápido no GitHub
1. Crie um repositório público no GitHub (ex.: `karaokebox`) e envie todos os arquivos desta pasta.
2. Edite `config.js` e cole o seu `firebaseConfig`.
3. Edite `playlists.json` e cole os links das suas playlists públicas de karaokê do YouTube.
4. No GitHub, vá em **Settings → Secrets and variables → Actions → New repository secret**:
   - Name: `YOUTUBE_API_KEY`
   - Secret: cole sua chave da YouTube Data API v3 (`AIza...`).
5. Vá em **Settings → Pages**, em *Branch* escolha `main` e clique em **Save**. Em 1 minuto seu link estará no ar!
6. Vá na aba **Actions → Atualizar Catálogo de Karaokê → Run workflow** para puxar as músicas pela primeira vez.
