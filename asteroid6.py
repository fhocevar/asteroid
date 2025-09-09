import pygame
import random
import math

# ------------------ Init ------------------
pygame.init()

# Configurações da tela
LARGURA, ALTURA = 500, 600
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Jogo da Nave")

# Cores
BRANCO = (255, 255, 255)
VERMELHO = (200, 0, 0)
AZUL = (0, 0, 200)
AMARELO = (255, 255, 0)
CINZA = (169, 169, 169)
MARROM = (139, 69, 19)
PRETO = (0, 0, 0)
CINZA_ESCURO = (20, 20, 20)

# ------------------ Assets ------------------
# Imagem da nave
try:
    nave_img = pygame.image.load("nave2.png").convert_alpha()
    nave_img = pygame.transform.scale(nave_img, (50, 50))
except pygame.error:
    nave_img = None

# Power-up
powerup_img = None
try:
    powerup_img = pygame.image.load("powerup.png").convert_alpha()
    powerup_img = pygame.transform.scale(powerup_img, (30, 30))
except pygame.error:
    powerup_img = None

# Sons com fallback silencioso
class _SomNulo:
    def play(self): 
        pass

try:
    som_explosao = pygame.mixer.Sound("explosao.wav")
except Exception:
    som_explosao = _SomNulo()

try:
    som_powerup = pygame.mixer.Sound("powerup.wav")
except Exception:
    som_powerup = _SomNulo()

try:
    som_tiro = pygame.mixer.Sound("tiro.wav")
except Exception:
    som_tiro = _SomNulo()

# ------------------ Player ------------------
nave = pygame.Rect(225, 450, 50, 50)
velocidade_nave = 5
vidas = 3
escudo_ativo = False

# ------------------ Asteroides/PowerUps/Tiros ------------------
asteroides = []
velocidade_asteroide = 3
tempo_ultimo_asteroide = 0

powerups = []
tempo_ultimo_powerup = 0

tiros = []
velocidade_tiro = 7

# ------------------ HUD ------------------
fonte = pygame.font.Font(None, 36)
pontuacao = 0

# ------------------ Céu Estrelado ------------------
STAR_MODE_UNICA = 1       # 1 pixel que pisca
STAR_MODE_CAMPO = 2       # campo com várias estrelas
modo_estrelas = STAR_MODE_CAMPO

qtd_estrelas = 140        # ajustável (A/Z)
pausar_estrelas = False

# Cada estrela: dict(x,y,vel,period,fase,tam)
def criar_estrela():
    camada = random.choices([0, 1, 2], weights=[0.6, 0.3, 0.1])[0]
    vel = [0.15, 0.35, 0.6][camada]
    tam = [1, 1, 2][camada]
    period = random.randint(250, 800)
    fase = random.randint(0, period)
    return {
        "x": random.randint(0, LARGURA - 1),
        "y": random.randint(0, ALTURA - 1),
        "vel": vel,
        "period": period,
        "fase": fase,
        "tam": tam
    }

def criar_campo_estrelas(n):
    return [criar_estrela() for _ in range(n)]

estrelas = criar_campo_estrelas(qtd_estrelas)

# estrela única (1px) que pisca
estrela_unica = {
    "x": LARGURA // 2,
    "y": ALTURA // 5,
    "period": 400,
    "fase": random.randint(0, 400)
}

# Estrelas cadentes ocasionais (bem raro)
meteoros = []  # cada um: dict(x,y,vx,vy,vida)

def tentar_spawn_meteoro():
    # chance pequena por frame
    if random.random() < 0.002:
        x = random.randint(0, LARGURA - 1)
        y = random.randint(-40, 0)
        ang = random.uniform(math.radians(65), math.radians(115))  # quase vertical
        vel = random.uniform(4.0, 6.0)
        vx, vy = vel * math.cos(ang), vel * math.sin(ang)
        meteoros.append({"x": x, "y": y, "vx": vx, "vy": vy, "vida": random.randint(40, 70)})

# ------------------ Desenho de Asteroide (polígono) ------------------
def desenhar_asteroide(asteroide, cor):
    lados = random.choice([6, 7, 8])
    raio = asteroide.width // 2
    centro = (asteroide.x + raio, asteroide.y + raio)
    pontos = []
    for i in range(lados):
        angulo = math.radians((360 / lados) * i)
        x = centro[0] + raio * math.cos(angulo)
        y = centro[1] + raio * math.sin(angulo)
        pontos.append((x, y))
    pygame.draw.polygon(tela, cor, pontos)

# ------------------ Loop Principal ------------------
rodando = True
clock = pygame.time.Clock()

while rodando:
    dt = clock.tick(60)
    tempo_atual = pygame.time.get_ticks()

    # Eventos
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False
        elif evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_SPACE:
                tiro = pygame.Rect(nave.x + 22, nave.y, 6, 15)
                tiros.append(tiro)
                som_tiro.play()
            elif evento.key == pygame.K_1:
                modo_estrelas = STAR_MODE_UNICA
            elif evento.key == pygame.K_2:
                modo_estrelas = STAR_MODE_CAMPO
            elif evento.key == pygame.K_a and modo_estrelas == STAR_MODE_CAMPO and qtd_estrelas < 600:
                qtd_estrelas += 20
                estrelas.extend(criar_campo_estrelas(20))
            elif evento.key == pygame.K_z and modo_estrelas == STAR_MODE_CAMPO and qtd_estrelas > 10:
                qtd_estrelas = max(10, qtd_estrelas - 20)
                estrelas = estrelas[:qtd_estrelas]
            elif evento.key == pygame.K_p:
                pausar_estrelas = not pausar_estrelas

    # Movimento da nave
    teclas = pygame.key.get_pressed()
    if teclas[pygame.K_LEFT] and nave.x > 0:
        nave.x -= velocidade_nave
    if teclas[pygame.K_RIGHT] and nave.x < LARGURA - 50:
        nave.x += velocidade_nave

    # ------------------ Fundo: Céu Estrelado ------------------
    tela.fill(PRETO)

    if modo_estrelas == STAR_MODE_UNICA:
        if not pausar_estrelas:
            estrela_unica["y"] += 0.1
            if estrela_unica["y"] >= ALTURA:
                estrela_unica["y"] = 0
                estrela_unica["x"] = random.randint(0, LARGURA - 1)
        on = ((tempo_atual + estrela_unica["fase"]) // estrela_unica["period"]) % 2 == 0
        cor = BRANCO if on else PRETO
        tela.fill(cor, (int(estrela_unica["x"]), int(estrela_unica["y"]), 1, 1))

    elif modo_estrelas == STAR_MODE_CAMPO:
        # (opcional) tenta criar um meteoro raro
        if not pausar_estrelas:
            tentar_spawn_meteoro()
        # estrelas
        for s in estrelas:
            if not pausar_estrelas:
                s["y"] += s["vel"]
                if s["y"] >= ALTURA:
                    s["y"] = -1
                    s["x"] = random.randint(0, LARGURA - 1)
                    s["period"] = random.randint(250, 800)
                    s["fase"] = random.randint(0, s["period"])
            on = ((tempo_atual + s["fase"]) // s["period"]) % 2 == 0
            cor = BRANCO if on else CINZA_ESCURO
            tela.fill(cor, (int(s["x"]), int(s["y"]), s["tam"], s["tam"]))

        # meteoros
        for m in meteoros[:]:
            if not pausar_estrelas:
                m["x"] += m["vx"]
                m["y"] += m["vy"]
                m["vida"] -= 1
            pygame.draw.line(tela, BRANCO, (m["x"], m["y"]), (m["x"] - m["vx"] * 2, m["y"] - m["vy"] * 2), 1)
            if m["vida"] <= 0 or m["y"] > ALTURA + 20 or m["x"] < -20 or m["x"] > LARGURA + 20:
                meteoros.remove(m)

    # ------------------ Spawns ------------------
    if tempo_atual - tempo_ultimo_asteroide > 700:
        asteroide = pygame.Rect(random.randint(0, LARGURA - 40), 0, 40, 40)
        asteroides.append(asteroide)
        tempo_ultimo_asteroide = tempo_atual

    if tempo_atual - tempo_ultimo_powerup > 5000:
        powerup = pygame.Rect(random.randint(0, LARGURA - 30), 0, 30, 30)
        powerups.append(powerup)
        tempo_ultimo_powerup = tempo_atual

    # ------------------ Movimentos ------------------
    for tiro in tiros[:]:
        tiro.y -= velocidade_tiro
        if tiro.y < 0:
            tiros.remove(tiro)

    for asteroide in asteroides[:]:
        asteroide.y += velocidade_asteroide
        if asteroide.y > ALTURA:
            asteroides.remove(asteroide)
            pontuacao += 1

    for powerup in powerups[:]:
        powerup.y += 2
        if powerup.y > ALTURA:
            powerups.remove(powerup)

    # ------------------ Colisões ------------------
    for powerup in powerups[:]:
        if nave.colliderect(powerup):
            escudo_ativo = True
            som_powerup.play()
            powerups.remove(powerup)

    for tiro in tiros[:]:
        acertou = False
        for asteroide in asteroides[:]:
            if tiro.colliderect(asteroide):
                tiros.remove(tiro)
                asteroides.remove(asteroide)
                pontuacao += 5
                som_explosao.play()
                acertou = True
                break
        if acertou:
            continue

    for asteroide in asteroides[:]:
        if nave.colliderect(asteroide):
            if escudo_ativo:
                escudo_ativo = False
            else:
                vidas -= 1
                som_explosao.play()
            asteroides.remove(asteroide)
            if vidas == 0:
                rodando = False

    # ------------------ Desenho entidades ------------------
    if nave_img:
        tela.blit(nave_img, (nave.x, nave.y))
    else:
        pygame.draw.rect(tela, (0, 255, 0), nave)

    for tiro in tiros:
        pygame.draw.rect(tela, AMARELO, tiro)

    for asteroide in asteroides:
        cor_asteroide = random.choice([MARROM, CINZA, BRANCO])
        desenhar_asteroide(asteroide, cor_asteroide)

    for powerup in powerups:
        if powerup_img:
            tela.blit(powerup_img, (powerup.x, powerup.y))
        else:
            pygame.draw.rect(tela, AZUL, powerup)

    # ------------------ HUD ------------------
    tela.blit(fonte.render(f"Pontos: {pontuacao}", True, BRANCO), (10, 10))
    tela.blit(fonte.render(f"Vidas: {vidas}", True, BRANCO), (400, 10))
    if escudo_ativo:
        tela.blit(fonte.render("Escudo Ativo!", True, AZUL), (175, 10))

    # dicas dos controles das estrelas
    dicas = [
        "1: estrela única  |  2: muitas estrelas",
        "A/Z: +/- estrelas (modo 2)   P: pausa estrelas"
    ]
    for i, msg in enumerate(dicas):
        t = pygame.font.Font(None, 24).render(msg, True, (180, 180, 180))
        tela.blit(t, (10, 40 + i * 18))

    pygame.display.flip()

pygame.quit()
