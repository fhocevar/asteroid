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

try:
    som_levelup = pygame.mixer.Sound("levelup.wav")
except Exception:
    som_levelup = _SomNulo()

# ------------------ Player ------------------
nave = pygame.Rect(225, 450, 50, 50)
velocidade_nave = 5
vidas = 3
escudo_ativo = False

# ------------------ Asteroides/PowerUps/Tiros ------------------
asteroides = []
tempo_ultimo_asteroide = 0  # intervalo varia por nível
powerups = []
tempo_ultimo_powerup = 0
tiros = []
velocidade_tiro = 7

# ------------------ HUD/Score ------------------
fonte = pygame.font.Font(None, 36)
fonte_peq = pygame.font.Font(None, 22)
pontuacao = 0

# ------------------ Progressão de Níveis ------------------
nivel = 1
MAX_NIVEIS = 10
# thresholds cumulativos: 30, 50, 70, ... até 30 + 20*9 = 210
BASE_PONTOS = 30
INCR_PONTOS = 20
def threshold_nivel(n):
    if n <= 1:
        return 0
    return BASE_PONTOS + INCR_PONTOS * (n - 2)

def proximo_threshold(n):
    # pontos necessários para ir do nível n -> n+1
    return BASE_PONTOS + INCR_PONTOS * (n - 1)

# parâmetros dinâmicos por nível
def velocidade_asteroide(n):
    return 3.0 + (n - 1) * 0.6  # 3.0 ... 8.4

def intervalo_spawn_ms(n):
    return max(240, 700 - (n - 1) * 45)  # 700 -> ~ 295

def chance_meteoro(n):
    # prob. por frame (60fps) ~ mais meteoro em níveis altos
    return 0.001 + (n - 1) * 0.0003  # 0.001 ... 0.0037

# ------------------ Céu Estrelado ------------------
STAR_MODE_UNICA = 1       # 1 pixel que pisca/fade
STAR_MODE_CAMPO = 2       # campo com várias estrelas
modo_estrelas = STAR_MODE_CAMPO

qtd_estrelas = 140        # ajustável (A/Z)
pausar_estrelas = False
usar_fade = True          # fade suave por padrão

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

# estrela única (1px) que pisca/fade
estrela_unica = {
    "x": LARGURA // 2,
    "y": ALTURA // 5,
    "period": 700,
    "fase": random.randint(0, 700)
}

# Estrelas cadentes ocasionais
meteoros = []  # cada um: dict(x,y,vx,vy,vida)
def tentar_spawn_meteoro(prob):
    if random.random() < prob:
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

# ------------------ Estados de jogo ------------------
rodando = True
vitoria = False  # true quando conclui nível 10
clock = pygame.time.Clock()

def resetar_jogo():
    global nave, vidas, escudo_ativo, asteroides, powerups, tiros
    global pontuacao, nivel, tempo_ultimo_asteroide, tempo_ultimo_powerup
    global estrelas, meteoros, vitoria
    nave = pygame.Rect(225, 450, 50, 50)
    vidas = 3
    escudo_ativo = False
    asteroides = []
    powerups = []
    tiros = []
    pontuacao = 0
    nivel = 1
    tempo_ultimo_asteroide = 0
    tempo_ultimo_powerup = 0
    estrelas = criar_campo_estrelas(qtd_estrelas)
    meteoros = []
    vitoria = False

while rodando:
    dt = clock.tick(60)
    tempo_atual = pygame.time.get_ticks()

    # Eventos
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False
        elif evento.type == pygame.KEYDOWN:
            if vitoria:
                if evento.key == pygame.K_r:
                    resetar_jogo()
                continue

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
            elif evento.key == pygame.K_f:
                usar_fade = not usar_fade

    # Se venceu, só mostra tela de vitória e espera R
    if vitoria:
        tela.fill(PRETO)
        msg1 = fonte.render("Parabéns, você venceu!", True, BRANCO)
        msg2 = fonte.render(f"Pontuação final: {pontuacao}", True, BRANCO)
        msg3 = fonte.render("Pressione R para jogar de novo", True, AZUL)
        tela.blit(msg1, (LARGURA//2 - msg1.get_width()//2, ALTURA//2 - 60))
        tela.blit(msg2, (LARGURA//2 - msg2.get_width()//2, ALTURA//2 - 15))
        tela.blit(msg3, (LARGURA//2 - msg3.get_width()//2, ALTURA//2 + 30))
        pygame.display.flip()
        continue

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

        if usar_fade:
            # Fade com seno
            t = (tempo_atual + estrela_unica["fase"]) / estrela_unica["period"] * 2 * math.pi
            intensidade = (math.sin(t) + 1) / 2  # 0..1
            val = int(80 + 175 * intensidade)   # 80..255
            cor = (val, val, val)
        else:
            on = ((tempo_atual + estrela_unica["fase"]) // estrela_unica["period"]) % 2 == 0
            cor = BRANCO if on else PRETO

        tela.fill(cor, (int(estrela_unica["x"]), int(estrela_unica["y"]), 1, 1))

    elif modo_estrelas == STAR_MODE_CAMPO:
        # (opcional) meteoro raro, chance escala com nível
        if not pausar_estrelas:
            tentar_spawn_meteoro(chance_meteoro(nivel))
        # estrelas
        for s in estrelas:
            if not pausar_estrelas:
                s["y"] += s["vel"]
                if s["y"] >= ALTURA:
                    s["y"] = -1
                    s["x"] = random.randint(0, LARGURA - 1)
                    s["period"] = random.randint(250, 800)
                    s["fase"] = random.randint(0, s["period"])

            if usar_fade:
                t = (tempo_atual + s["fase"]) / s["period"] * 2 * math.pi
                intensidade = (math.sin(t) + 1) / 2  # 0..1
                val = int(70 + 185 * intensidade)    # 70..255
                cor = (val, val, val)
            else:
                on = ((tempo_atual + s["fase"]) // s["period"]) % 2 == 0
                cor = BRANCO if on else CINZA_ESCURO

            tela.fill(cor, (int(s["x"]), int(s["y"]), s["tam"], s["tam"]))

        # meteoros
        for m in meteoros[:]:
            if not pausar_estrelas:
                m["x"] += m["vx"]
                m["y"] += m["vy"]
                m["vida"] -= 1
            pygame.draw.line(tela, BRANCO, (m["x"], m["y"]),
                             (m["x"] - m["vx"] * 2, m["y"] - m["vy"] * 2), 1)
            if m["vida"] <= 0 or m["y"] > ALTURA + 20 or m["x"] < -20 or m["x"] > LARGURA + 20:
                meteoros.remove(m)

    # ------------------ Spawns (dinâmicos por nível) ------------------
    intervalo_atual = intervalo_spawn_ms(nivel)
    if tempo_atual - tempo_ultimo_asteroide > intervalo_atual:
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

    vel_ast = velocidade_asteroide(nivel)
    for asteroide in asteroides[:]:
        asteroide.y += vel_ast
        if asteroide.y > ALTURA:
            asteroides.remove(asteroide)
            pontuacao += 1  # passou reto -> +1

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
                pontuacao += 5  # acertou -> +5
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
                # game over simples (sem tela); poderia adicionar uma tela aqui também
                # para este pedido, focamos na tela de vitória
                pontuacao = 0
                nivel = 1

    # ------------------ Progressão de Nível ------------------
    if nivel < MAX_NIVEIS:
        if pontuacao >= proximo_threshold(nivel):
            nivel += 1
            som_levelup.play()
    else:
        # Se já está no nível 10 e passa do último threshold -> vitória
        if pontuacao >= proximo_threshold(MAX_NIVEIS):
            vitoria = True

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
        tela.blit(fonte.render("Escudo Ativo!", True, AZUL), (170, 10))

    # Nível atual e próximo objetivo
    if nivel < MAX_NIVEIS:
        alvo = proximo_threshold(nivel)
        hud_nivel = f"Nível: {nivel}/10  |  Próx.: {alvo}"
    else:
        alvo = proximo_threshold(MAX_NIVEIS)
        hud_nivel = f"Nível: {nivel}/10  |  Objetivo Final: {alvo}"
    tela.blit(fonte_peq.render(hud_nivel, True, (200, 200, 200)), (10, 46))

    # dicas de controle das estrelas
    dicas = [
        "1: estrela única  |  2: muitas estrelas   F: fade on/off",
        "A/Z: +/- estrelas (modo 2)   P: pausa estrelas"
    ]
    for i, msg in enumerate(dicas):
        t = fonte_peq.render(msg, True, (150, 150, 150))
        tela.blit(t, (10, 66 + i * 18))

    pygame.display.flip()

pygame.quit()
