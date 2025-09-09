import pygame
import random

pygame.init()

LARGURA, ALTURA = 500, 600
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Jogo da Nave")

BRANCO = (255, 255, 255)
VERMELHO = (200, 0, 0)

nave_img = pygame.image.load("nave.png")
nave_img = pygame.transform.scale(nave_img, (50, 50))

nave = pygame.Rect(225, 500, 50, 50)
velocidade_nave = 5

asteroides = []
velocidade_asteroide = 3
tempo_ultimo_asteroide = 0

fonte = pygame.font.Font(None, 36)
pontuacao = 0

rodando = True
clock = pygame.time.Clock()

while rodando:
    tela.fill((0, 0, 0))
    tempo_atual = pygame.time.get_ticks()

    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False

    teclas = pygame.key.get_pressed()
    if teclas[pygame.K_LEFT] and nave.x > 0:
        nave.x -= velocidade_nave
    if teclas[pygame.K_RIGHT] and nave.x < LARGURA - 50:
        nave.x += velocidade_nave

    if tempo_atual - tempo_ultimo_asteroide > 700:
        asteroide = pygame.Rect(random.randint(0, LARGURA - 40), 0, 40, 40)
        asteroides.append(asteroide)
        tempo_ultimo_asteroide = tempo_atual

    for asteroide in asteroides[:]:
        asteroide.y += velocidade_asteroide
        if asteroide.y > ALTURA:
            asteroides.remove(asteroide)
            pontuacao += 1

    for asteroide in asteroides:
        if nave.colliderect(asteroide):
            rodando = False

    tela.blit(nave_img, (nave.x, nave.y))

    for asteroide in asteroides:
        pygame.draw.rect(tela, VERMELHO, asteroide)

    texto = fonte.render(f"Pontos: {pontuacao}", True, BRANCO)
    tela.blit(texto, (10, 10))

    pygame.display.flip()
    clock.tick(30)

pygame.quit()
