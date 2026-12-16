#!/usr/bin/env python3
"""Junta os trechos das várias máquinas num arquivo por destino, com tom/timbre e -14 LUFS.

Uso: juntar.py <pasta_do_pedido> <pasta_trechos> <pasta_saida>
Saída: <saida>/<arquivo>.wav (48 kHz mono, para montagem), <saida>/ouvir/<arquivo>.mp3 e
<saida>/relatorio.json (só números). Nada aqui imprime texto do roteiro.

Tom e timbre (pedido.json):
 - tom_semitons: muda a altura da voz (mais grave < 0 < mais aguda).
 - timbre_semitons: muda o "corpo" da voz sem mudar altura nem ritmo (formantes);
   valores de -2 a +2 já deixam a voz claramente diferente da referência.
"""
import glob, json, os, subprocess, sys
from collections import defaultdict
from pathlib import Path


def filtro(tom: float, timbre: float) -> str:
    f = 2 ** (timbre / 12)  # desloca formantes: muda velocidade+altura, depois devolve as duas
    partes = ["aresample=48000"]
    if abs(timbre) > 1e-6:
        partes += [f"asetrate=48000*{f:.6f}", "aresample=48000", f"atempo={1 / f:.6f}"]
    alvo = (2 ** (tom / 12)) / (f if abs(timbre) > 1e-6 else 1)
    if abs(alvo - 1) > 1e-6:
        partes.append(f"rubberband=pitch={alvo:.6f}:formant=preserved")
    return ",".join(partes + ["loudnorm=I=-14:TP=-1.5:LRA=11"])


def main():
    ped_dir, trechos, saida = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    pedido = json.loads((ped_dir / "pedido.json").read_text(encoding="utf-8"))
    af = filtro(float(pedido.get("tom_semitons", 0)), float(pedido.get("timbre_semitons", 0)))
    (saida / "ouvir").mkdir(parents=True, exist_ok=True)
    grupos = defaultdict(list)
    for f in sorted(glob.glob(str(trechos / "*__*.wav"))):
        nome, idx = Path(f).stem.rsplit("__", 1)
        grupos[nome].append((int(idx), f))
    for nome, itens in grupos.items():
        lista = trechos / f"_{nome}.txt"
        lista.write_text("".join(f"file '{os.path.abspath(f)}'\n" for _, f in sorted(itens)))
        base = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                "-af", af, "-ar", "48000"]
        subprocess.run(base + ["-ac", "1", "-c:a", "pcm_s16le", str(saida / f"{nome}.wav")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(saida / f"{nome}.wav"), "-ac", "2",
                        "-c:a", "libmp3lame", "-b:a", "192k", str(saida / "ouvir" / f"{nome}.mp3")], check=True)
    rels = [json.load(open(f)) for f in sorted(glob.glob(str(trechos / "parte_*.json")))]
    audio = sum(i["audio_s"] for p in rels for i in p["itens"])
    cpu = sum(i["cpu_s"] for p in rels for i in p["itens"])
    r = {"arquivos": len(grupos), "partes": len(rels), "audio_segundos": round(audio, 1),
         "cpu_segundos_somados": round(cpu, 1), "cpu_por_segundo_de_audio": round(cpu / max(audio, 0.1), 2),
         "filtro": af}
    (saida / "relatorio.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in r.items()})


if __name__ == "__main__":
    main()
