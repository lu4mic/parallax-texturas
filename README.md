# Mapeamento de Texturas

Exercicio de mapeamento de texturas, transformacoes e movimento em camadas.

## Como executar

```bash
poetry install
poetry run python main.py
```

O programa usa as imagens em `assets/` e gera automaticamente algumas texturas auxiliares:

- `wall_tiled.png`, fundo repetido da cena
- `ground_tiled.png`, chao repetido da cena
- `sprite_player.png`, sprite de gato gerado pelo projeto

As camadas se deslocam com velocidades diferentes: o fundo anda mais devagar e o chao acompanha mais o personagem.

## Controles

- `Seta esquerda/direita`: move o personagem horizontalmente.
- `Seta cima/baixo`: move o personagem verticalmente dentro da area do jogo.
- `ESC`: fecha a janela.
