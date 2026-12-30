#!/usr/bin/env python3
"""Clonagem de voz com Chatterbox Multilingual (MIT) em CPU, dividida em várias máquinas.

Uso: clonar.py <pasta_do_pedido> <parte> <total_partes> <pasta_saida>
A pasta do pedido (baixada do Drive, nunca versionada aqui) tem pedido.json:
  {"texto": "texto.json" | "texto.txt", "referencia": "ref.wav", "partes": 8,
   "tom_semitons": 0, "timbre_semitons": 0, "pular_arquivos": []}
 - .txt: um parágrafo por linha, vira um arquivo só
 - .json: {"blocos": [{"arquivo": "X.wav", "texto": "...", "referencia": "opcional.wav"}]}
O texto vira trechos de até ~24 palavras, divididos em partes seguidas, uma por máquina.
Cada parte grava um WAV por trecho + parte_<n>.json (só números, sem texto).
"""
from __future__ import annotations
import json, os, re, sys, time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

ROOT = Path(".")  # pasta do pedido, definida em main()
REF = Path("ref.wav")
AJUSTE = {"exaggeration": 0.35, "cfg_weight": 0.3, "temperature": 0.75}
SEED = 17
PULAR: list[str] = []
REFS: dict[str, Path] = {}  # referência por arquivo (personagens)
PAUSA_BLOCO, PAUSA_PARAGRAFO = 0.25, 0.7


def entrada(caminho: Path) -> list[tuple[str, str]]:
    """[(arquivo_destino, paragrafo)]. No .json, cada bloco pode ter "referencia" (WAV no repo)."""
    if caminho.suffix == ".json":
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        pular = set(PULAR)
        dados["blocos"] = [b for b in dados["blocos"] if b["arquivo"] not in pular]
        for b in dados["blocos"]:
            if b.get("referencia"):
                REFS[Path(b["arquivo"]).stem] = ROOT / b["referencia"]
        return [(Path(b["arquivo"]).stem, b["texto"].strip()) for b in dados["blocos"]]
    return [(caminho.stem, l.strip()) for l in caminho.read_text(encoding="utf-8").splitlines() if l.strip()]


def blocos(pars: list[tuple[str, str]]) -> list[tuple[str, bool, str]]:
    """(trecho, fim_de_paragrafo, arquivo). Quebra por frase; junta frases curtas até ~24 palavras."""
    saida = []
    for arq, par in pars:
        frases = re.split(r"(?<=[.!?…])\s+", par)
        atual: list[str] = []
        for f in frases:
            if atual and len(" ".join(atual + [f]).split()) > 24:
                saida.append([" ".join(atual), False, arq]); atual = []
            atual.append(f)
        if atual:
            saida.append([" ".join(atual), False, arq])
        saida[-1][1] = True
    return [tuple(b) for b in saida]


def dividir(lista: list, total: int) -> list[list[int]]:
    """Divide índices em `total` faixas seguidas com número de palavras parecido."""
    pesos = [len(b[0].split()) for b in lista]
    alvo, faixas, atual, soma = sum(pesos) / total, [], [], 0
    for i, p in enumerate(pesos):
        atual.append(i); soma += p
        if soma >= alvo * (len(faixas) + 1) and len(faixas) < total - 1:
            faixas.append(atual); atual = []
    faixas.append(atual)
    while len(faixas) < total:
        faixas.append([])
    return faixas


def main() -> int:
    global ROOT, REF
    ROOT = Path(sys.argv[1]).resolve()
    parte, total, out = int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
    pedido = json.loads((ROOT / "pedido.json").read_text(encoding="utf-8"))
    texto = ROOT / pedido["texto"]
    REF = ROOT / pedido.get("referencia", "ref.wav")
    PULAR.extend(pedido.get("pular_arquivos", []))
    # Ajuste opcional por pedido (sem ele, fica o padrão de sempre): {"exaggeration": 0.5, "cfg_weight": 0.5, "temperature": 0.8}
    for k, v in (pedido.get("ajuste") or {}).items():
        if k not in AJUSTE:
            raise SystemExit(f"ajuste desconhecido: {k} (use {', '.join(AJUSTE)})")
        v = float(v)
        if not (0 <= v <= (1.5 if k == "exaggeration" else 1.0 if k == "cfg_weight" else 1.5)):
            raise SystemExit(f"ajuste fora da faixa: {k}={v}")
        AJUSTE[k] = v
    out.mkdir(parents=True, exist_ok=True)
    lista = blocos(entrada(texto))
    meus = dividir(lista, total)[parte]
    rel = {"parte": parte, "total": total, "blocos": len(meus), "cpu": os.cpu_count(), "itens": []}
    if not meus:
        (out / f"parte_{parte:03d}.json").write_text(json.dumps(rel), encoding="utf-8")
        return 0
    torch.set_num_threads(os.cpu_count() or 2)
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    t0 = time.time()
    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    ref_atual = None
    rel["carregar_segundos"] = round(time.time() - t0, 1)
    sr = model.sr
    for i in meus:
        txt, fim_par, arq = lista[i]
        ref = REFS.get(arq, REF)
        if ref != ref_atual:
            model.prepare_conditionals(str(ref), exaggeration=AJUSTE["exaggeration"])
            ref_atual = ref
        torch.manual_seed(SEED + i)
        t1 = time.time()
        wav = model.generate(txt, language_id="pt", **AJUSTE).squeeze(0).cpu().numpy().astype(np.float32)
        ultimo = i == len(lista) - 1 or lista[i + 1][2] != arq
        if not ultimo:
            wav = np.concatenate([wav, np.zeros(int(sr * (PAUSA_PARAGRAFO if fim_par else PAUSA_BLOCO)), dtype=np.float32)])
        sf.write(out / f"{arq}__{i:04d}.wav", wav, sr)
        item = {"bloco": i, "arquivo": arq, "palavras": len(txt.split()), "audio_s": round(len(wav) / sr, 1), "cpu_s": round(time.time() - t1, 1)}
        rel["itens"].append(item)
        print(f"[parte {parte}] {item}", flush=True)
    (out / f"parte_{parte:03d}.json").write_text(json.dumps(rel, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
