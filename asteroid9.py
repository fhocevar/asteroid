import pygame
import random
import math
import os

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
VERDE = (0, 200, 0)
ROXO = (160, 32, 240)
LARANJA = (255, 140, 0)
CIANO = (0, 200, 200)
ROSA = (255, 105, 180)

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

try:
    som_firework = pygame.mixer.Sound("firework.wav")
except Exception:
    som_firework = _SomNulo()

# ------------------ High Score Persistente ------------------
HIGHSCORE_ARQ = "highscore.txt"

def carregar_highscore():
    try:
        if os.path.exists(HIGHSCORE_ARQ):
            with open(HIGHSCORE_ARQ, "r", encoding="utf-8") as f:
                return int(f.read().strip() or "0")
    except Exception:
        pass
    return 0

def salvar_highscore(valor):
    try:
        with open(HIGHSCORE_ARQ, "w", encoding="utf-8") as f:
            f.write(str(int(valor)))
    except Exception:
        pass

high_score = carregar_highscore()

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
fonte_grande = pygame.font.Font(None, 54)
pontuacao = 0

# ------------------ Progressão de Níveis (tempo) ------------------
nivel = 1
MAX_NIVEIS = 10
LEVEL_DURATION_MS = 60_000   # 1 minuto por nível (gameplay)
INTRO_DUR_MS = 4000          # 3-2-1-GO (~4s)
TRANSITION_DUR_MS = 2500     # tela "Parabéns" entre níveis

# parâmetros dinâmicos por nível
def velocidade_asteroide(n):
    return 3.0 + (n - 1) * 0.6  # 3.0 ... 8.4

def intervalo_spawn_ms(n):
    return max(240, 700 - (n - 1) * 45)  # 700 -> ~295

def chance_meteoro(n):
    # prob. por frame (60fps) ~ mais meteoro em níveis altos
    return 0.001 + (n - 1) * 0.0003  # 0.001 ... ~0.0037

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
ESTADO_JOGO = "level_intro"  # level_intro | playing | level_transition | victory
level_intro = {"inicio_ms": 0}
level_timer = {"inicio_ms": 0}

transicao_nivel = {"inicio_ms": 0, "nivel_destino": None}

# Confetes e fogos para a tela de vitória
confetes = []   # cada: {x,y,vx,vy,rot,vr,cor,vida,tam}
fireworks = []  # lista de partículas (cada: {x,y,vx,vy,cor,vida})

def resetar_jogo():
    global nave, vidas, escudo_ativo, asteroides, powerups, tiros
    global pontuacao, nivel, tempo_ultimo_asteroide, tempo_ultimo_powerup
    global estrelas, meteoros, confetes, fireworks, ESTADO_JOGO
    global level_intro, level_timer, transicao_nivel
    nave = pygame.Rect(225, 450, 50, 50)
    vidas = 3
    escudo_ativo = False
    asteroides = []
    powerups = []
    tiros = []
    pontuacao = 0
    # nível 1 começa com intro (3-2-1-GO)
    nivel = 1
    tempo_ultimo_asteroide = 0
    tempo_ultimo_powerup = 0
    estrelas = criar_campo_estrelas(qtd_estrelas)
    meteoros = []
    confetes = []
    fireworks = []
    ESTADO_JOGO = "level_intro"
    level_intro = {"inicio_ms": pygame.time.get_ticks()}  # marca começo da intro
    level_timer = {"inicio_ms": 0}
    transicao_nivel = {"inicio_ms": 0, "nivel_destino": None}

# ------------------ Helpers: UI ------------------
def desenhar_painel_central(titulo, subtitulo, cor_titulo=BRANCO, cor_sub=BRANCO):
    # Fundo semi-transparente
    overlay = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    tela.blit(overlay, (0, 0))
    # Caixa
    caixa = pygame.Rect(40, ALTURA//2 - 90, LARGURA - 80, 180)
    pygame.draw.rect(tela, (40, 40, 40), caixa, border_radius=12)
    pygame.draw.rect(tela, (120, 120, 120), caixa, width=2, border_radius=12)
    # Textos
    t1 = fonte_grande.render(titulo, True, cor_titulo)
    t2 = fonte.render(subtitulo, True, cor_sub)
    tela.blit(t1, (LARGURA//2 - t1.get_width()//2, caixa.y + 25))
    tela.blit(t2, (LARGURA//2 - t2.get_width()//2, caixa.y + 95))

def desenhar_level_intro(nivel, tempo_decorrido_ms):
    # Mostra "Nível X" + 3-2-1-GO durante INTRO_DUR_MS
    overlay = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    tela.blit(overlay, (0, 0))

    titulo = fonte_grande.render(f"NÍVEL {nivel}", True, AMARELO)
    tela.blit(titulo, (LARGURA//2 - titulo.get_width()//2, ALTURA//2 - 120))

    # cronômetro 3-2-1-GO
    t = tempo_decorrido_ms
    # 0-1000 -> "3", 1000-2000 -> "2", 2000-3000 -> "1", 3000-4000 -> "GO!"
    if t < 1000:
        txt = "3"
    elif t < 2000:
        txt = "2"
    elif t < 3000:
        txt = "1"
    elif t < 4000:
        txt = "GO!"
    else:
        txt = ""

    if txt:
        grande = pygame.font.Font(None, 120)
        cont = grande.render(txt, True, BRANCO)
        tela.blit(cont, (LARGURA//2 - cont.get_width()//2, ALTURA//2 - 40))

def iniciar_level_play():
    global ESTADO_JOGO, level_timer
    ESTADO_JOGO = "playing"
    level_timer["inicio_ms"] = pygame.time.get_ticks()

def iniciar_transicao(n_destino):
    global ESTADO_JOGO, transicao_nivel
    ESTADO_JOGO = "level_transition"
    transicao_nivel["inicio_ms"] = pygame.time.get_ticks()
    transicao_nivel["nivel_destino"] = n_destino

# ------------------ Vitória: Confetes & Fogos ------------------
def spawn_confete():
    x = random.randint(0, LARGURA)
    y = -10
    vx = random.uniform(-1.0, 1.0)
    vy = random.uniform(1.5, 3.0)
    rot = random.uniform(0, 360)
    vr = random.uniform(-6, 6)
    cor = random.choice([AMARELO, VERDE, ROXO, LARANJA, CIANO, ROSA, BRANCO])
    vida = random.randint(120, 240)
    tam = random.randint(4, 8)
    confetes.append({"x": x, "y": y, "vx": vx, "vy": vy, "rot": rot, "vr": vr, "cor": cor, "vida": vida, "tam": tam})

def spawn_fogo():
    x = random.randint(60, LARGURA - 60)
    y = ALTURA - 10
    for _ in range(random.randint(35, 55)):
        ang = random.uniform(0, 2*math.pi)
        vel = random.uniform(1.5, 4.0)
        vx = math.cos(ang) * vel
        vy = -abs(math.sin(ang) * vel) - random.uniform(1.0, 2.5)
        cor = random.choice([AMARELO, VERDE, ROXO, LARANJA, CIANO, ROSA, BRANCO])
        vida = random.randint(45, 80)
        fireworks.append({"x": x, "y": y - random.randint(160, 260), "vx": vx, "vy": vy, "cor": cor, "vida": vida})
    som_firework.play()

def atualizar_desenhar_confetes():
    g = 0.03
    for c in confetes[:]:
        c["x"] += c["vx"]
        c["y"] += c["vy"]
        c["vy"] += g
        c["rot"] += c["vr"]
        c["vida"] -= 1
        tam = c["tam"]
        pygame.draw.polygon(
            tela,
            c["cor"],
            [
                (c["x"] + tam*math.cos(math.radians(c["rot"])), c["y"] + tam*math.sin(math.radians(c["rot"]))),
                (c["x"] - tam*math.sin(math.radians(c["rot"])), c["y"] + tam*math.cos(math.radians(c["rot"]))),
                (c["x"] - tam*math.cos(math.radians(c["rot"])), c["y"] - tam*math.sin(math.radians(c["rot"]))),
                (c["x"] + tam*math.sin(math.radians(c["rot"])), c["y"] - tam*math.cos(math.radians(c["rot"]))),
            ],
        )
        if c["vida"] <= 0 or c["y"] > ALTURA + 20:
            confetes.remove(c)

def atualizar_desenhar_fogos():
    g = 0.02
    for p in fireworks[:]:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["vy"] += g
        p["vida"] -= 1
        if p["vida"] <= 0:
            fireworks.remove(p)
            continue
        pygame.draw.circle(tela, p["cor"], (int(p["x"]), int(p["y"])), 2)

# ------------------ Loop Principal ------------------
clock = pygame.time.Clock()
resetar_jogo()

while True:
    dt = clock.tick(60)
    tempo_atual = pygame.time.get_ticks()

    # Eventos globais
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            pygame.quit()
            raise SystemExit

        if ESTADO_JOGO == "victory":
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_r:
                resetar_jogo()
        # nos estados level_intro e level_transition não há interação (automáticos)
        elif ESTADO_JOGO == "playing":
            if evento.type == pygame.KEYDOWN:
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

    # ------------------ Render do fundo (sempre) ------------------
    tela.fill(PRETO)

    # Céu estrelado
    if modo_estrelas == STAR_MODE_UNICA:
        if not pausar_estrelas:
            estrela_unica["y"] += 0.1
            if estrela_unica["y"] >= ALTURA:
                estrela_unica["y"] = 0
                estrela_unica["x"] = random.randint(0, LARGURA - 1)

        if usar_fade:
            t = (tempo_atual + estrela_unica["fase"]) / estrela_unica["period"] * 2 * math.pi
            intensidade = (math.sin(t) + 1) / 2
            val = int(80 + 175 * intensidade)
            cor = (val, val, val)
        else:
            on = ((tempo_atual + estrela_unica["fase"]) // estrela_unica["period"]) % 2 == 0
            cor = BRANCO if on else PRETO
        tela.fill(cor, (int(estrela_unica["x"]), int(estrela_unica["y"]), 1, 1))
    else:
        if not pausar_estrelas:
            tentar_spawn_meteoro(chance_meteoro(nivel))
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
                intensidade = (math.sin(t) + 1) / 2
                val = int(70 + 185 * intensidade)
                cor = (val, val, val)
            else:
                on = ((tempo_atual + s["fase"]) // s["period"]) % 2 == 0
                cor = BRANCO if on else CINZA_ESCURO
            tela.fill(cor, (int(s["x"]), int(s["y"]), s["tam"], s["tam"]))
        for m in meteoros[:]:
            if not pausar_estrelas:
                m["x"] += m["vx"]
                m["y"] += m["vy"]
                m["vida"] -= 1
            pygame.draw.line(tela, BRANCO, (m["x"], m["y"]),
                             (m["x"] - m["vx"] * 2, m["y"] - m["vy"] * 2), 1)
            if m["vida"] <= 0 or m["y"] > ALTURA + 20 or m["x"] < -20 or m["x"] > LARGURA + 20:
                meteoros.remove(m)

    # ================== ESTADOS ==================
    if ESTADO_JOGO == "victory":
        # Troféu
        pygame.draw.rect(tela, (210, 180, 140), (LARGURA//2 - 70, ALTURA//2 + 80, 140, 20), border_radius=6)
        pygame.draw.rect(tela, (184, 134, 11), (LARGURA//2 - 60, ALTURA//2 + 60, 120, 20), border_radius=6)
        pygame.draw.rect(tela, (218, 165, 32), (LARGURA//2 - 15, ALTURA//2 + 20, 30, 40))
        pygame.draw.ellipse(tela, (255, 215, 0), (LARGURA//2 - 90, ALTURA//2 - 40, 180, 100))
        pygame.draw.ellipse(tela, (255, 235, 130), (LARGURA//2 - 70, ALTURA//2 - 20, 140, 60))

        t1 = fonte_grande.render("PARABÉNS! VOCÊ VENCEU!", True, BRANCO)
        t2 = fonte.render("Pressione R para jogar novamente", True, AZUL)
        t3 = fonte_peq.render(f"High Score: {high_score}", True, (200, 200, 200))
        tela.blit(t1, (LARGURA//2 - t1.get_width()//2, 60))
        tela.blit(t2, (LARGURA//2 - t2.get_width()//2, 110))
        tela.blit(t3, (LARGURA//2 - t3.get_width()//2, 150))

        if random.random() < 0.2:
            for _ in range(3):
                spawn_confete()
        atualizar_desenhar_confetes()

        if random.random() < 0.02:
            spawn_fogo()
        atualizar_desenhar_fogos()

        pygame.display.flip()
        continue

    elif ESTADO_JOGO == "level_transition":
        # Mensagem entre níveis (automática)
        titulo = f"Parabéns! Você passou o nível {nivel}"
        subtitulo = f"Prepare-se: Nível {transicao_nivel['nivel_destino']}"
        desenhar_painel_central(titulo, subtitulo, cor_titulo=AMARELO, cor_sub=BRANCO)

        if tempo_atual - transicao_nivel["inicio_ms"] >= TRANSITION_DUR_MS:
            # inicia tela de introdução do próximo nível (com countdown)
            nivel = transicao_nivel["nivel_destino"]
            ESTADO_JOGO = "level_intro"
            level_intro["inicio_ms"] = pygame.time_get_ticks()

        pygame.display.flip()
        continue

    elif ESTADO_JOGO == "level_intro":
        # Mostra NÍVEL X + contagem regressiva automática
        elapsed_intro = tempo_atual - level_intro["inicio_ms"]
        desenhar_level_intro(nivel, elapsed_intro)

        # Após intro, começa o gameplay do nível e inicia timer de 1 min
        if elapsed_intro >= INTRO_DUR_MS:
            iniciar_level_play()

        # HUD por informação
        tela.blit(fonte_peq.render(f"Nível: {nivel}/{MAX_NIVEIS}", True, (200, 200, 200)), (10, 10))
        pygame.display.flip()
        continue

    # ================== GAMEPLAY (playing) ==================
    # Movimento da nave
    teclas = pygame.key.get_pressed()
    if teclas[pygame.K_LEFT] and nave.x > 0:
        nave.x -= velocidade_nave
    if teclas[pygame.K_RIGHT] and nave.x < LARGURA - 50:
        nave.x += velocidade_nave

    # Spawns dependentes do nível
    intervalo_atual = intervalo_spawn_ms(nivel)
    if tempo_atual - tempo_ultimo_asteroide > intervalo_atual:
        asteroide = pygame.Rect(random.randint(0, LARGURA - 40), 0, 40, 40)
        asteroides.append(asteroide)
        tempo_ultimo_asteroide = tempo_atual

    if tempo_atual - tempo_ultimo_powerup > 5000:
        powerup = pygame.Rect(random.randint(0, LARGURA - 30), 0, 30, 30)
        powerups.append(powerup)
        tempo_ultimo_powerup = tempo_atual

    # Movimentos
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

    # Colisões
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
                # Atualiza high score e reinicia tudo
                if pontuacao > high_score:
                    high_score = pontuacao
                    salvar_highscore(high_score)
                resetar_jogo()
                continue

    # Atualiza High Score em tempo real (se preferir só ao final, remova este bloco)
    if pontuacao > high_score:
        high_score = pontuacao
        salvar_highscore(high_score)

    # --- Controle de tempo do nível (1 minuto) ---
    elapsed_level = tempo_atual - level_timer["inicio_ms"]
    restante = max(0, LEVEL_DURATION_MS - elapsed_level)

    # Quando o tempo do nível acaba, vai para transição ou vitória
    if elapsed_level >= LEVEL_DURATION_MS:
        if nivel < MAX_NIVEIS:
            som_levelup.play()
            iniciar_transicao(nivel + 1)
        else:
            # Vitória final
            # garante salvar recorde
            if pontuacao > high_score:
                high_score = pontuacao
                salvar_highscore(high_score)
            ESTADO_JOGO = "victory"
            for _ in range(60):
                spawn_confete()
            for _ in range(2):
                spawn_fogo()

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

    # HUD principal
    tela.blit(fonte.render(f"Pontos: {pontuacao}", True, BRANCO), (10, 10))
    tela.blit(fonte.render(f"Vidas: {vidas}", True, BRANCO), (400, 10))
    tela.blit(fonte_peq.render(f"High Score: {high_score}", True, (200, 200, 200)), (10, 46))
    if escudo_ativo:
        tela.blit(fonte.render("Escudo Ativo!", True, AZUL), (170, 10))

    # Info de nível + tempo restante
    seg_rest = int((restante + 999) / 1000)
    hud_nivel = f"Nível: {nivel}/{MAX_NIVEIS}  |  Tempo: {seg_rest:02d}s"
    tela.blit(fonte_peq.render(hud_nivel, True, (200, 200, 200)), (10, 66))

    # dicas de controle das estrelas
    dicas = [
        "1: estrela única  |  2: muitas estrelas   F: fade on/off",
        "A/Z: +/- estrelas (modo 2)   P: pausa estrelas"
    ]
    for i, msg in enumerate(dicas):
        t = fonte_peq.render(msg, True, (150, 150, 150))
        tela.blit(t, (10, 86 + i * 18))

    pygame.display.flip()
