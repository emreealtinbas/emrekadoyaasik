/**
 * Hediye Seçici — Piksel-Art Aşk Animasyon Motoru (Emre & Kado)
 * 5 farklı el yapımı piksel-art sahnesi:
 *  0) chase_fight    : Kovalamaca + yolun ortasında komik kavga + kovalamacaya devam
 *  1) cupid_hug      : Koşarken aşk oku + kızın bayılması + kalkıp sarılmaları
 *  2) flower_surprise: Diz çöküp piksel çiçek buketi verme + sevinç zıplaması
 *  3) rain_umbrella  : Yağmurda şemsiye tutma + yağmurun kalplere dönüşmesi
 *  4) gift_box       : Kurdeleli piksel hediye kutusu sürprizi + birlikte dans
 */
(function () {
  "use strict";

  const W = 280;
  const H = 116;
  const GROUND_Y = 92;

  const SCENES = [
    {
      id: "chase_fight",
      duration: 9.2,
      caption: "Biraz kovalamaca, minik bir tartışma... ama sonu hep aşk ♥",
    },
    {
      id: "cupid_hug",
      duration: 9.6,
      caption: "Tam kalbinden vuruldun aşkım! Kalk sarılalım ♥",
    },
    {
      id: "flower_surprise",
      duration: 7.4,
      caption: "Sana dünyanın en güzel çiçekleri bile az kalır ♥",
    },
    {
      id: "rain_umbrella",
      duration: 7.8,
      caption: "Yağmur yağsa da hep yanındayım aşkım ♥",
    },
    {
      id: "gift_box",
      duration: 7.8,
      caption: "Sana en yakışacak hediyeyi bulmak için görev başındayız ♥",
    },
  ];

  // Piksel kalp çizici (size = 1 piksel ölçeği)
  function drawHeart(ctx, x, y, scale, color) {
    const pattern = [
      "0110110",
      "1111111",
      "1111111",
      "0111110",
      "0011100",
      "0001000",
    ];
    ctx.fillStyle = color || "#ff4b6e";
    for (let r = 0; r < pattern.length; r++) {
      for (let c = 0; c < pattern[r].length; c++) {
        if (pattern[r][c] === "1") {
          ctx.fillRect(Math.round(x + c * scale), Math.round(y + r * scale), scale, scale);
        }
      }
    }
    // Küçük beyaz parlama pikseli
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(Math.round(x + 1 * scale), Math.round(y + 1 * scale), scale, scale);
  }

  function drawStar(ctx, x, y, s, color) {
    ctx.fillStyle = color || "#ffd452";
    ctx.fillRect(Math.round(x), Math.round(y - s), s, s * 3);
    ctx.fillRect(Math.round(x - s), Math.round(y), s * 3, s);
  }

  function drawCloud(ctx, x, y) {
    ctx.fillStyle = "rgba(255,255,255,0.88)";
    ctx.fillRect(Math.round(x + 4), Math.round(y), 16, 4);
    ctx.fillRect(Math.round(x), Math.round(y + 4), 24, 5);
    ctx.fillRect(Math.round(x + 6), Math.round(y - 3), 10, 3);
  }

  function drawBackground(ctx, t, isRainy) {
    // Pastel gökyüzü katmanları (retro piksel bantları)
    const sky = isRainy
      ? ["#dce6f7", "#e8eaf8", "#f4ecf8", "#faeef2"]
      : ["#fde4e1", "#fdeee4", "#fdf5ec", "#fffaf5"];
    for (let i = 0; i < 4; i++) {
      ctx.fillStyle = sky[i];
      ctx.fillRect(0, i * 23, W, 24);
    }

    // Kayan bulutlar
    drawCloud(ctx, ((W - t * 9) % (W + 40)) - 20, 14);
    drawCloud(ctx, ((W + 110 - t * 6) % (W + 40)) - 20, 24);
    drawCloud(ctx, ((W + 210 - t * 11) % (W + 40)) - 20, 11);

    // Çimen zemin
    ctx.fillStyle = "#b7e1c4";
    ctx.fillRect(0, GROUND_Y, W, 6);
    ctx.fillStyle = "#9ad3ae";
    ctx.fillRect(0, GROUND_Y + 6, W, H - GROUND_Y - 6);

    // Zemin piksel çiçekleri
    for (let i = 0; i < 9; i++) {
      const fx = (i * 34 + 12) % W;
      ctx.fillStyle = "#76b88e";
      ctx.fillRect(fx, GROUND_Y - 2, 2, 3);
      ctx.fillStyle = i % 3 === 0 ? "#ff8fa3" : i % 3 === 1 ? "#ffd166" : "#c4a7e7";
      ctx.fillRect(fx - 1, GROUND_Y - 4, 4, 2);
    }
  }

  /**
   * Koyu kahverengi saçlı erkek (Emre) — 16x24 piksel tabanlı
   * pose: 'run' | 'idle' | 'angry' | 'bow' | 'kneel' | 'hug' | 'carry'
   */
  function drawBoy(ctx, x, y, opts) {
    const o = opts || {};
    const flip = !!o.flip;
    const pose = o.pose || "run";
    const frame = o.frame || 0;
    const heartAbove = o.heartAbove !== false;

    ctx.save();
    ctx.translate(Math.round(x), Math.round(y));
    if (flip) ctx.scale(-1, 1);

    // Gölge
    ctx.fillStyle = "rgba(64, 42, 34, 0.14)";
    ctx.fillRect(-7, -1, 14, 2);

    const bob = pose === "run" ? (frame % 2 === 0 ? -1 : 0) : 0;
    const dy = pose === "kneel" ? 4 : bob;

    // Bacaklar / ayakkabılar
    ctx.fillStyle = "#2f3645";
    if (pose === "kneel") {
      ctx.fillRect(-5, -5, 5, 4);
      ctx.fillRect(1, -3, 6, 3);
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(-6, -2, 4, 2);
      ctx.fillRect(5, -2, 3, 2);
    } else if (pose === "run") {
      const step = frame % 2 === 0 ? 3 : -3;
      ctx.fillRect(-4 + step, -7 + dy, 3, 6);
      ctx.fillRect(1 - step, -7 + dy, 3, 6);
      ctx.fillStyle = "#f4f4f4";
      ctx.fillRect(-4 + step, -2 + dy, 4, 2);
      ctx.fillRect(1 - step, -2 + dy, 4, 2);
    } else {
      ctx.fillRect(-4, -7 + dy, 3, 6);
      ctx.fillRect(1, -7 + dy, 3, 6);
      ctx.fillStyle = "#f4f4f4";
      ctx.fillRect(-4, -2 + dy, 4, 2);
      ctx.fillRect(1, -2 + dy, 4, 2);
    }

    // Gövde (şık koyu pastel mavi sweatshirt)
    ctx.fillStyle = "#5271a8";
    ctx.fillRect(-5, -15 + dy, 10, 8);
    ctx.fillStyle = "#6c8cc4";
    ctx.fillRect(-3, -14 + dy, 6, 6);

    // Kollar
    ctx.fillStyle = "#5271a8";
    if (pose === "bow") {
      ctx.fillRect(4, -14 + dy, 5, 3);
      ctx.fillRect(-7, -14 + dy, 3, 3);
    } else if (pose === "angry") {
      const armUp = frame % 2 === 0 ? -17 : -14;
      ctx.fillRect(4, armUp + dy, 4, 3);
      ctx.fillRect(-8, -15 + dy, 3, 3);
    } else if (pose === "hug" || pose === "kneel" || pose === "carry") {
      ctx.fillRect(4, -14 + dy, 5, 3);
    } else {
      const swing = pose === "run" ? (frame % 2 === 0 ? -2 : 2) : 0;
      ctx.fillRect(-7, -14 + dy + swing, 2, 5);
      ctx.fillRect(5, -14 + dy - swing, 2, 5);
    }

    // Kafa
    ctx.fillStyle = "#f8d3b5";
    ctx.fillRect(-5, -24 + dy, 10, 9);

    // Koyu kahverengi saç (gür, hafif dağınık)
    ctx.fillStyle = "#3a2113";
    ctx.fillRect(-6, -27 + dy, 12, 4);
    ctx.fillRect(-6, -24 + dy, 2, 4);
    ctx.fillRect(4, -24 + dy, 2, 2);
    ctx.fillRect(-4, -28 + dy, 8, 2);
    // Koyu saç vurgusu
    ctx.fillStyle = "#24130a";
    ctx.fillRect(-5, -27 + dy, 4, 2);
    ctx.fillRect(1, -26 + dy, 4, 2);

    // Yüz (göz + tatlı yanak)
    ctx.fillStyle = "#1f1512";
    ctx.fillRect(-2, -20 + dy, 2, 2);
    ctx.fillRect(2, -20 + dy, 2, 2);
    ctx.fillStyle = "#f29ca8";
    ctx.fillRect(-4, -18 + dy, 2, 1);
    ctx.fillRect(3, -18 + dy, 2, 1);
    if (pose === "angry") {
      ctx.fillStyle = "#3a2113";
      ctx.fillRect(-2, -22 + dy, 2, 1);
      ctx.fillRect(2, -22 + dy, 2, 1);
    } else {
      // Gülümseme
      ctx.fillStyle = "#b85c63";
      ctx.fillRect(0, -17 + dy, 2, 1);
    }

    // Yay (aşk oku sahnesinde)
    if (pose === "bow") {
      ctx.fillStyle = "#b56b45";
      ctx.fillRect(9, -18 + dy, 2, 10);
      ctx.fillRect(8, -19 + dy, 2, 2);
      ctx.fillRect(8, -9 + dy, 2, 2);
      ctx.fillStyle = "#fff";
      ctx.fillRect(7, -17 + dy, 1, 8);
    }

    ctx.restore();

    // Erkeğin kafasının üstünde zıplayan piksel kalp
    if (heartAbove) {
      const hBob = Math.sin((o.time || 0) * 7) * 2;
      const hScale = o.bigHeart ? 2 : 1.4;
      drawHeart(ctx, x - 3.5 * hScale, y - 37 + dy + hBob, hScale, "#ff3b6b");
    }
  }

  /**
   * Açık kahverengi uzun saçlı kız (Kado)
   * pose: 'run' | 'idle' | 'angry' | 'faint' | 'hug' | 'jump'
   */
  function drawGirl(ctx, x, y, opts) {
    const o = opts || {};
    const flip = !!o.flip;
    const pose = o.pose || "run";
    const frame = o.frame || 0;

    ctx.save();
    ctx.translate(Math.round(x), Math.round(y));

    // Bayılma pozu (yatay!)
    if (pose === "faint") {
      ctx.fillStyle = "rgba(64, 42, 34, 0.14)";
      ctx.fillRect(-13, -1, 26, 2);

      // Yatay açık kahverengi saç
      ctx.fillStyle = "#b57e4c";
      ctx.fillRect(-14, -9, 9, 8);
      ctx.fillStyle = "#d19c68";
      ctx.fillRect(-12, -8, 4, 4);
      // Yüz
      ctx.fillStyle = "#fce0c8";
      ctx.fillRect(-7, -9, 8, 7);
      // Kapalı gözler (X_X tatlı baygınlık)
      ctx.fillStyle = "#4d3224";
      ctx.fillRect(-5, -7, 3, 1);
      ctx.fillRect(-5, -4, 3, 1);
      ctx.fillStyle = "#f498aa";
      ctx.fillRect(-2, -6, 2, 2);
      // Pastel elbise
      ctx.fillStyle = "#eb7e98";
      ctx.fillRect(1, -9, 10, 7);
      ctx.fillStyle = "#f8a6ba";
      ctx.fillRect(2, -8, 7, 5);
      // Bacaklar
      ctx.fillStyle = "#fce0c8";
      ctx.fillRect(11, -7, 4, 4);
      ctx.fillStyle = "#fff";
      ctx.fillRect(14, -7, 2, 4);

      // Başının üstünde dönen yıldız ve kalp
      const ang = (o.time || 0) * 5;
      drawHeart(ctx, -8 + Math.cos(ang) * 7, -21 + Math.sin(ang) * 2, 1, "#ff4b6e");
      drawStar(ctx, -4 + Math.cos(ang + 3.1) * 7, -18 + Math.sin(ang + 3.1) * 2, 1.5, "#ffd166");

      ctx.restore();
      return;
    }

    if (flip) ctx.scale(-1, 1);

    // Gölge
    ctx.fillStyle = "rgba(64, 42, 34, 0.14)";
    ctx.fillRect(-7, -1, 14, 2);

    const bob =
      pose === "jump"
        ? -Math.abs(Math.sin((o.time || 0) * 9)) * 8
        : pose === "run"
        ? frame % 2 === 0
          ? -1
          : 0
        : 0;

    // Bacaklar & ayakkabı
    ctx.fillStyle = "#fce0c8";
    if (pose === "run") {
      const step = frame % 2 === 0 ? 3 : -3;
      ctx.fillRect(-3 + step, -6 + bob, 2, 5);
      ctx.fillRect(1 - step, -6 + bob, 2, 5);
      ctx.fillStyle = "#fff";
      ctx.fillRect(-3 + step, -2 + bob, 4, 2);
      ctx.fillRect(1 - step, -2 + bob, 4, 2);
    } else {
      ctx.fillRect(-3, -6 + bob, 2, 5);
      ctx.fillRect(1, -6 + bob, 2, 5);
      ctx.fillStyle = "#fff";
      ctx.fillRect(-3, -2 + bob, 3, 2);
      ctx.fillRect(1, -2 + bob, 3, 2);
    }

    // Uzun açık kahverengi arka saç (koşarken arkaya uçar!)
    const hairWave = pose === "run" ? (frame % 2 === 0 ? -3 : -1) : 0;
    ctx.fillStyle = "#a8703f";
    ctx.fillRect(-7 + hairWave, -22 + bob, 4, 12);
    ctx.fillRect(-5, -23 + bob, 10, 10);

    // Pastel pembe/şeftali elbise (A-kesim tatlı etek)
    ctx.fillStyle = "#ea7c96";
    ctx.fillRect(-5, -14 + bob, 10, 8);
    ctx.fillRect(-6, -9 + bob, 12, 4);
    ctx.fillStyle = "#f9adc0";
    ctx.fillRect(-3, -13 + bob, 6, 4);

    // Kollar
    ctx.fillStyle = "#fce0c8";
    if (pose === "angry") {
      const up = frame % 2 === 0 ? -17 : -14;
      ctx.fillRect(-8, up + bob, 3, 3);
      ctx.fillRect(5, -14 + bob, 3, 3);
    } else if (pose === "jump") {
      ctx.fillRect(-7, -18 + bob, 2, 5);
      ctx.fillRect(5, -18 + bob, 2, 5);
    } else if (pose === "hug") {
      ctx.fillRect(-7, -13 + bob, 4, 3);
    } else {
      const sw = pose === "run" ? (frame % 2 === 0 ? 2 : -2) : 0;
      ctx.fillRect(-7, -13 + bob + sw, 2, 4);
      ctx.fillRect(5, -13 + bob - sw, 2, 4);
    }

    // Kafa
    ctx.fillStyle = "#fce0c8";
    ctx.fillRect(-5, -23 + bob, 10, 9);

    // Açık kahverengi üst saç + kakül + ışıltı
    ctx.fillStyle = "#b57e4c";
    ctx.fillRect(-6, -26 + bob, 12, 4);
    ctx.fillRect(-6, -23 + bob, 2, 7);
    ctx.fillRect(4, -23 + bob, 2, 5);
    ctx.fillStyle = "#d4a06c";
    ctx.fillRect(-4, -26 + bob, 5, 2);
    ctx.fillRect(2, -25 + bob, 3, 1);

    // Küçük pastel toka
    ctx.fillStyle = "#ffd166";
    ctx.fillRect(-5, -24 + bob, 2, 2);

    // Gözler & yanak
    ctx.fillStyle = "#2b1d17";
    ctx.fillRect(-2, -19 + bob, 2, 2);
    ctx.fillRect(2, -19 + bob, 2, 2);
    ctx.fillStyle = "#f69eb0";
    ctx.fillRect(-4, -17 + bob, 2, 1);
    ctx.fillRect(3, -17 + bob, 2, 1);
    ctx.fillStyle = "#c95b6e";
    ctx.fillRect(0, -16 + bob, 2, 1);

    ctx.restore();
  }

  function drawFightCloud(ctx, cx, cy, t) {
    // Çizgi-film kavga toz bulutu + ünlem & şimşek
    const pulse = Math.sin(t * 18) * 3;
    ctx.fillStyle = "rgba(255, 248, 240, 0.92)";
    ctx.fillRect(Math.round(cx - 20 - pulse), Math.round(cy - 24), 40 + pulse * 2, 20);
    ctx.fillRect(Math.round(cx - 14), Math.round(cy - 30 - pulse * 0.5), 28, 30);

    // Kavga sembolleri (!, #, şimşek)
    ctx.fillStyle = "#e05263";
    ctx.fillRect(Math.round(cx - 18), Math.round(cy - 35 + Math.sin(t * 20) * 2), 3, 8);
    ctx.fillRect(Math.round(cx - 18), Math.round(cy - 25 + Math.sin(t * 20) * 2), 3, 2);

    ctx.fillStyle = "#f4a261";
    ctx.fillRect(Math.round(cx + 12), Math.round(cy - 36 + Math.cos(t * 22) * 2), 6, 2);
    ctx.fillRect(Math.round(cx + 14), Math.round(cy - 34 + Math.cos(t * 22) * 2), 6, 2);
    ctx.fillRect(Math.round(cx + 12), Math.round(cy - 32 + Math.cos(t * 22) * 2), 6, 2);

    drawStar(ctx, cx + Math.cos(t * 15) * 16, cy - 28 + Math.sin(t * 15) * 6, 2, "#ffd166");
    drawStar(ctx, cx - Math.cos(t * 13) * 16, cy - 16 + Math.sin(t * 13) * 5, 2, "#ff6b8b");
  }

  function drawLoveArrow(ctx, x, y) {
    ctx.fillStyle = "#c97b5d";
    ctx.fillRect(Math.round(x - 10), Math.round(y), 16, 2);
    // Arka tüy
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(Math.round(x - 12), Math.round(y - 2), 4, 2);
    ctx.fillRect(Math.round(x - 12), Math.round(y + 2), 4, 2);
    // Kalp uç
    drawHeart(ctx, x + 3, y - 3, 1.2, "#ff2e63");
  }

  function drawBouquet(ctx, x, y) {
    ctx.fillStyle = "#5ba87c";
    ctx.fillRect(Math.round(x), Math.round(y - 2), 3, 6);
    ctx.fillStyle = "#ff4b6e";
    ctx.fillRect(Math.round(x - 2), Math.round(y - 6), 4, 4);
    ctx.fillStyle = "#ff8fa3";
    ctx.fillRect(Math.round(x + 2), Math.round(y - 5), 3, 3);
    ctx.fillStyle = "#ffd166";
    ctx.fillRect(Math.round(x), Math.round(y - 8), 3, 3);
  }

  function drawUmbrella(ctx, x, y) {
    // Sap
    ctx.fillStyle = "#6c4f3d";
    ctx.fillRect(Math.round(x), Math.round(y - 22), 2, 16);
    // Pastel şemsiye kubbesi
    ctx.fillStyle = "#e37b89";
    ctx.fillRect(Math.round(x - 18), Math.round(y - 26), 38, 6);
    ctx.fillRect(Math.round(x - 13), Math.round(y - 30), 28, 4);
    ctx.fillRect(Math.round(x - 6), Math.round(y - 32), 14, 2);
    ctx.fillStyle = "#f9c6d0";
    ctx.fillRect(Math.round(x - 8), Math.round(y - 29), 6, 8);
    ctx.fillRect(Math.round(x + 4), Math.round(y - 29), 6, 8);
  }

  function drawGiftBox(ctx, x, y, opened) {
    ctx.fillStyle = "#b98ee0";
    ctx.fillRect(Math.round(x - 8), Math.round(y - 12), 16, 12);
    ctx.fillStyle = "#ffd166";
    ctx.fillRect(Math.round(x - 1), Math.round(y - 12), 3, 12);
    if (!opened) {
      ctx.fillStyle = "#d4b2f0";
      ctx.fillRect(Math.round(x - 9), Math.round(y - 15), 18, 4);
      ctx.fillStyle = "#ff5d8f";
      ctx.fillRect(Math.round(x - 4), Math.round(y - 18), 3, 3);
      ctx.fillRect(Math.round(x + 1), Math.round(y - 18), 3, 3);
    } else {
      ctx.fillStyle = "#d4b2f0";
      ctx.fillRect(Math.round(x - 14), Math.round(y - 22), 12, 4);
    }
  }

  function renderScene(ctx, sceneId, t) {
    const frame = Math.floor(t * 7);
    const isRainy = sceneId === "rain_umbrella";
    drawBackground(ctx, t, isRainy);

    if (sceneId === "chase_fight") {
      // 0..3.1s: Koşarak ortaya gel
      // 3.1..5.4s: Yolun yarısında komik kavga!
      // 5.4..9.2s: Kovalamacaya devam (sağdan çık)
      if (t < 3.1) {
        const p = t / 3.1;
        const girlX = -14 + p * 164; // -14 -> 150
        const boyX = girlX - 38;
        drawBoy(ctx, boyX, GROUND_Y, { pose: "run", frame, time: t, heartAbove: true });
        drawGirl(ctx, girlX, GROUND_Y, { pose: "run", frame, time: t });
      } else if (t < 5.4) {
        const ft = t - 3.1;
        const shake = Math.sin(ft * 26) * 2;
        drawBoy(ctx, 124 + shake, GROUND_Y, { pose: "angry", frame, time: t, heartAbove: false });
        drawGirl(ctx, 154 - shake, GROUND_Y, { pose: "angry", flip: true, frame, time: t });
        if (ft > 0.35 && ft < 1.95) {
          drawFightCloud(ctx, 139, GROUND_Y - 2, ft);
        }
      } else {
        const p = (t - 5.4) / 3.8;
        const girlX = 156 + p * 155;
        const boyX = 122 + p * 158;
        drawBoy(ctx, boyX, GROUND_Y, { pose: "run", frame, time: t, heartAbove: true, bigHeart: true });
        drawGirl(ctx, girlX, GROUND_Y, { pose: "run", frame, time: t });
        // Kızın üstünde şirin bir gülüş/kalp kıvılcımı
        if (p < 0.7) {
          drawHeart(ctx, girlX - 4, GROUND_Y - 36 - p * 12, 1.2, "#ff85a2");
        }
      }
    } else if (sceneId === "cupid_hug") {
      // 0..2.2s: Koşuşturma
      // 2.2..3.6s: Erkek yay çekip aşk oku atar
      // 3.6..5.6s: Ok kıza çarpar, kız bayılır, erkek yanına koşar
      // 5.6..9.6s: Kız kalkar, sıkıca sarılırlar + dev kalpler yükselir!
      if (t < 2.2) {
        const p = t / 2.2;
        const girlX = 60 + p * 115; // -> 175
        const boyX = 10 + p * 85;   // -> 95
        drawBoy(ctx, boyX, GROUND_Y, { pose: "run", frame, time: t, heartAbove: true });
        drawGirl(ctx, girlX, GROUND_Y, { pose: "run", frame, time: t });
      } else if (t < 3.6) {
        const p = (t - 2.2) / 1.4;
        const girlX = 175 + p * 25; // -> 200
        drawBoy(ctx, 95, GROUND_Y, { pose: "bow", frame, time: t, heartAbove: true });
        drawGirl(ctx, girlX, GROUND_Y, { pose: "run", frame, time: t });
        if (p > 0.25) {
          const ap = (p - 0.25) / 0.75;
          const ax = 108 + ap * (girlX - 110);
          const ay = GROUND_Y - 15 - Math.sin(ap * Math.PI) * 10;
          drawLoveArrow(ctx, ax, ay);
        }
      } else if (t < 5.8) {
        const p = (t - 3.6) / 2.2;
        const boyX = 95 + Math.min(1, p * 1.25) * 82; // -> 177
        drawGirl(ctx, 198, GROUND_Y, { pose: "faint", time: t });
        drawBoy(ctx, boyX, GROUND_Y, {
          pose: p < 0.8 ? "run" : "idle",
          frame,
          time: t,
          heartAbove: true,
          bigHeart: true,
        });
        if (p < 0.35) {
          for (let i = 0; i < 4; i++) {
            drawHeart(ctx, 192 + Math.cos(i * 1.6) * p * 36, GROUND_Y - 16 - p * 30, 1.1, "#ff4b6e");
          }
        }
      } else {
        const p = (t - 5.8) / 3.8;
        // Kalkıp sıkıca sarılma!
        drawBoy(ctx, 140, GROUND_Y, { pose: "hug", time: t, heartAbove: false });
        drawGirl(ctx, 151, GROUND_Y, { pose: "hug", flip: true, time: t });
        // Yükselen piksel kalpler şöleni
        for (let i = 0; i < 6; i++) {
          const phase = (p * 1.8 + i * 0.22) % 1;
          const hx = 132 + ((i * 19) % 34) - 6 + Math.sin(t * 4 + i) * 4;
          const hy = GROUND_Y - 28 - phase * 55;
          drawHeart(ctx, hx, hy, i % 2 === 0 ? 1.8 : 1.2, i % 2 === 0 ? "#ff3b6b" : "#ff85a2");
        }
      }
    } else if (sceneId === "flower_surprise") {
      // Erkek koşup diz çöküp çiçek buketi verir, kız zıplar!
      if (t < 2.5) {
        const p = t / 2.5;
        const boyX = 20 + p * 95;
        drawBoy(ctx, boyX, GROUND_Y, { pose: "run", frame, time: t, heartAbove: true });
        drawBouquet(ctx, boyX + 8, GROUND_Y - 11);
        drawGirl(ctx, 165, GROUND_Y, { pose: "idle", flip: true, time: t });
      } else {
        const p = (t - 2.5) / 4.9;
        drawBoy(ctx, 122, GROUND_Y, { pose: "kneel", time: t, heartAbove: true, bigHeart: true });
        drawBouquet(ctx, 134, GROUND_Y - 11);
        drawGirl(ctx, 158, GROUND_Y, { pose: "jump", flip: true, time: t });
        for (let i = 0; i < 8; i++) {
          const phase = (p * 1.5 + i * 0.17) % 1;
          drawHeart(ctx, 118 + i * 10, GROUND_Y - 30 - phase * 48, 1.2, i % 2 ? "#ff4b6e" : "#ffd166");
        }
      }
    } else if (sceneId === "rain_umbrella") {
      // Yağmurda şemsiye altında birlikte yürüyüş -> damlalar kalbe dönüşür
      const walkX = 65 + Math.min(1, t / 7.8) * 140;
      const boyX = walkX;
      const girlX = walkX + 18;
      // Yağmur damlaları (yarıdan sonra pembe kalplere dönüşür!)
      for (let i = 0; i < 22; i++) {
        const rx = (i * 29 + t * 22) % W;
        const ry = (i * 19 + t * 75) % (GROUND_Y - 4);
        if (t > 3.2 && i % 3 === 0) {
          drawHeart(ctx, rx, ry, 0.9, "#ff7aa2");
        } else {
          ctx.fillStyle = "#7ba6de";
          ctx.fillRect(Math.round(rx), Math.round(ry), 1, 5);
        }
      }
      drawBoy(ctx, boyX, GROUND_Y, { pose: "run", frame: Math.floor(t * 4), time: t, heartAbove: false });
      drawGirl(ctx, girlX, GROUND_Y, { pose: "run", frame: Math.floor(t * 4), time: t });
      drawUmbrella(ctx, boyX + 9, GROUND_Y - 12);
      drawHeart(ctx, boyX + 6, GROUND_Y - 52 + Math.sin(t * 6) * 2, 1.5, "#ff3b6b");
    } else if (sceneId === "gift_box") {
      // Erkek kocaman hediye kutusu getirir, açılınca kalpler ve yıldızlar fışkırır!
      if (t < 2.6) {
        const p = t / 2.6;
        const bx = 25 + p * 92;
        drawBoy(ctx, bx, GROUND_Y, { pose: "carry", frame, time: t, heartAbove: true });
        drawGiftBox(ctx, bx + 13, GROUND_Y - 2, false);
        drawGirl(ctx, 178, GROUND_Y, { pose: "idle", flip: true, time: t });
      } else {
        const p = (t - 2.6) / 5.2;
        const open = p > 0.18;
        drawBoy(ctx, 114, GROUND_Y, { pose: open ? "idle" : "carry", time: t, heartAbove: true });
        drawGiftBox(ctx, 144, GROUND_Y, open);
        drawGirl(ctx, 174, GROUND_Y, { pose: open ? "jump" : "idle", flip: true, time: t });
        if (open) {
          for (let i = 0; i < 8; i++) {
            const ang = -Math.PI * 0.15 - (i / 7) * Math.PI * 0.7;
            const dist = ((p - 0.18) * 1.7) % 1;
            const px = 144 + Math.cos(ang) * dist * 58;
            const py = GROUND_Y - 14 + Math.sin(ang) * dist * 54;
            if (i % 2 === 0) drawHeart(ctx, px, py, 1.3, "#ff3b6b");
            else drawStar(ctx, px, py, 1.8, "#ffd166");
          }
        }
      }
    }
  }

  /**
   * Bir <canvas> öğesi üzerinde piksel-art sahne oynatıcısı başlatır.
   * mode: "loop_all" (hoşgeldin ekranı: tüm sahneler sırayla!) | "single" (ara sahne: tek sahne oynar)
   */
  function createPixelStage(canvas, options) {
    const opts = options || {};
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext("2d");
    ctx.imageSmoothingEnabled = false;

    let sceneIdx = typeof opts.sceneIndex === "number" ? opts.sceneIndex % SCENES.length : 0;
    let rafId = null;
    let startedAt = performance.now();
    let stopped = false;

    function notifyCaption() {
      if (typeof opts.onSceneChange === "function") {
        opts.onSceneChange(SCENES[sceneIdx], sceneIdx);
      }
    }
    notifyCaption();

    function tick(now) {
      if (stopped) return;
      const elapsed = (now - startedAt) / 1000;
      const cur = SCENES[sceneIdx];

      if (elapsed >= cur.duration) {
        if (opts.mode === "single") {
          stopped = true;
          if (typeof opts.onComplete === "function") opts.onComplete();
          return;
        }
        sceneIdx = (sceneIdx + 1) % SCENES.length;
        startedAt = now;
        notifyCaption();
      }

      const localT = (now - startedAt) / 1000;
      ctx.clearRect(0, 0, W, H);
      renderScene(ctx, SCENES[sceneIdx].id, localT);
      rafId = requestAnimationFrame(tick);
    }

    rafId = requestAnimationFrame(tick);

    return {
      stop() {
        stopped = true;
        if (rafId) cancelAnimationFrame(rafId);
      },
      nextScene() {
        sceneIdx = (sceneIdx + 1) % SCENES.length;
        startedAt = performance.now();
        notifyCaption();
      },
    };
  }

  window.PixelLoveEngine = {
    SCENES,
    createPixelStage,
  };
})();
