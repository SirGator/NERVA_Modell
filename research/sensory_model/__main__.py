"""Lokales NERVA-Modell für zeitlich geordnete Bildänderungen."""

import argparse
import json
import sys
from pathlib import Path

from sensory_organization.foreground import VIEWS
from sensory_organization.trials import NOVEL, targets

from .fragments import CHALLENGES, INTERRUPTED
from .hemisphere_demo import evaluate as hemispheres
from .memory_demo import evaluate
from .model import Model, executable
from .placement_demo import evaluate as placement
from .practice_order import SCHEDULES
from .questions import PAIRS, PROFILES
from .recall_demo import evaluate as recall
from .retina import RETINAS
from .rules_demo import RULE_OPTIONS
from .rules_demo import evaluate as rules
from .samples import (
    DEFAULT_SEED,
    SIGNS,
    curriculum,
    demonstrate,
    fit_example,
    stimulation,
    teaching,
)
from .thresholds import Shift
from .timing_tissue import (
    EXPOSURES,
    GAINS,
    LEARNING,
    PARTS,
    PROBES,
    SHAPES,
    TimingTissue,
)
from .visual_placement import SIGNS as VM_SIGNS
from .visual_placement import VIEWS as VM_VIEWS


def read(path):
    if str(path) == "-":
        return json.load(sys.stdin)
    return json.loads(path.read_bytes())


def setup():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--binary", type=Path, default=executable(), help="Pfad zu sensory_organization")
    commands = p.add_subparsers(dest="action", required=True)
    graph = commands.add_parser(
        "hemispheres", help="Erhalt zweier Bildfolgen im regulären Sehmodell prüfen"
    )
    graph.add_argument("--seed", type=int, default=31720)
    graph.add_argument("--architecture", choices=("cortical", "hippocampal"), default="cortical")
    division = graph.add_mutually_exclusive_group()
    division.add_argument("--native", action="store_true", help="Räumliche Referenz verwenden")
    division.add_argument("--hemispheres", type=int, help="Anzahl der Teile (Standard 4)")
    division.add_argument(
        "--hemisphere-sizes",
        type=lambda s: [int(v) for v in s.split(",")],
        help="Größen mit Komma getrennt, in Summe 256",
    )
    graph.add_argument("--bridges", type=int, help="Ausgehende Brücken je Zelle (0 bis 4)")
    wiring = graph.add_mutually_exclusive_group()
    wiring.add_argument("--layers", type=int, help="Schichten pro Teil")
    wiring.add_argument("--clusters", type=int, help="Zellgruppen pro Teil")
    graph.add_argument("--vm-binary", type=Path, help="Pfad zum Programm visual_placement")
    learning = commands.add_parser(
        "rules", help="Lernregel und Gewichtsänderungen in einer Bildpause prüfen"
    )
    learning.add_argument("--seed", type=int, default=31650)
    learning.add_argument(
        "--architecture", choices=("cortical", "hippocampal"), default="hippocampal"
    )
    for parser, default in ((graph, "pair"), (learning, "automatic")):
        parser.add_argument(
            "--rule",
            "--learning-rule",
            choices=tuple(RULE_OPTIONS),
            default=default,
            help="Lernregel (Standard %(default)s)",
        )
        parser.add_argument(
            "--neuromodulation", action="store_true", help="Lokale Neuromodulation aktivieren"
        )
    learning.add_argument("--vm-binary", type=Path, help="Pfad zum Programm visual_placement")
    vm = commands.add_parser("placement", help="Gewichte am regulären visuellen Modell vergleichen")
    vm.add_argument("--seed", type=int, default=31620)
    vm.add_argument("--architecture", choices=("cortical", "hippocampal", "both"), default="both")
    vm.add_argument(
        "--view",
        choices=VM_VIEWS,
        default="bold",
        help="Ansicht für das zusätzliche Einzelbeispiel",
    )
    vm.add_argument(
        "--letter",
        choices=tuple(VM_SIGNS),
        default="i",
        help="Zeichen für das zusätzliche Einzelbeispiel",
    )
    vm.add_argument("--vm-binary", type=Path, help="Pfad zum Programm visual_placement")
    vm.add_argument(
        "--reset-release",
        action="store_true",
        help="Kurzfristige synaptische Freisetzung auf beiden Seiten zurücksetzen",
    )
    vm.add_argument(
        "--transfer-cells",
        action="store_true",
        help="Spannung und vorübergehende Zellzustände zwischen beiden Verläufen übertragen, einschließlich Freisetzungskontrolle",
    )
    test = commands.add_parser(
        "recall", help="Alte Antworten nach zwei entgegengesetzten Vorgeschichten prüfen"
    )
    test.add_argument("--seed", type=int, default=31301)
    test.add_argument("--view", choices=NOVEL, help="Nur eine der drei neuen Ansichten prüfen")
    test.add_argument("--questions", choices=PAIRS[1:], default="uf")
    test.add_argument("--question-memory", choices=PROFILES, default="target")
    test.add_argument(
        "--regional", action="store_true", help="Vorhersage auf aktive Bereiche begrenzen"
    )
    test.add_argument(
        "--motion", default="000", help="Cursorbewegung der drei Bilder während der Prüfung"
    )
    test.add_argument(
        "--gate-shift", type=float, default=0.0, help="Änderung der Auswahlschwellen (Standard 0)"
    )
    test.add_argument(
        "--prediction-shift",
        type=float,
        default=0.55,
        help="Änderung der Vorhersageschwellen (Standard 0.55)",
    )
    demo = commands.add_parser("demo", help="Üben, neu laden und beide Bedeutungen prüfen")
    memory = commands.add_parser(
        "memory",
        help="Zwei Fragepaare nach jeweils 96 Übungen auf den geladenen Modellen prüfen",
    )
    memory.add_argument(
        "--view", choices=NOVEL, help="Standardmäßig werden alle drei neuen Ansichten geprüft"
    )
    memory.add_argument(
        "--questions", choices=PAIRS[1:], default="uf", help="Fragen der zweiten Übungsphase"
    )
    memory.add_argument(
        "--motion", default="000", help="Cursorbewegung der drei Bilder während der Prüfung"
    )
    train = commands.add_parser("train", help="Ein Modell in einem neuen Verzeichnis speichern")
    sample = commands.add_parser(
        "sample", help="Eine rohe Bildfolge mit Aufnahmen und gerasterten Fragen ausgeben"
    )
    predict = commands.add_parser("predict", help="Ein Modell auf Bildfolgen anwenden")
    resume = commands.add_parser("learn", help="Mit weiteren Bildfolgen einen neuen Stand erzeugen")
    flashes = commands.add_parser(
        "flashes", help="96 Lichtreize ohne Bewegungsbeispiele auf die Zeitregion geben"
    )
    flashes.add_argument("model", type=Path)
    flashes.add_argument("output", type=Path)
    flashes.add_argument(
        "--mode",
        choices=EXPOSURES,
        default="split",
        help="Zweimal zehn Elektroden mit 180 µs Abstand, alle 20 zugleich oder keine Eingabe",
    )
    lessons = commands.add_parser("lessons", help="Rohe Übungsfolgen für den Befehl learn erzeugen")
    for cmd in (memory, lessons):
        cmd.add_argument(
            "--practice",
            choices=SCHEDULES,
            default="short" if cmd is memory else None,
            help="Nach 96 alten und 96 neuen Übungen weitere 96 (short) oder 192 (long) neue Beispiele zeigen. oldN und newN wechseln alle N Beispiele und beginnen mit dem alten oder neuen Paar. Bei lessons beziehen sich --world, --offset und --blocks auf die ganze Folge.",
        )
    lessons.add_argument("--seed", type=int, default=DEFAULT_SEED)
    lessons.add_argument(
        "--world", type=int, choices=(0, 1), default=0, help="Bedeutung der beiden Fragebilder"
    )
    lessons.add_argument(
        "--offset", type=int, default=0, help="Anzahl vorangegangener Blöcke für die Reihenfolge"
    )
    lessons.add_argument(
        "--blocks", type=int, default=2, help="Anzahl neuer Blöcke zu je 48 Übungen"
    )
    lessons.add_argument(
        "--alternate", action="store_true", help="Bewegungen für i und m sowie c und x tauschen"
    )
    for cmd in (demo, train, sample):
        cmd.add_argument("--view", default="bold", choices=VIEWS)
    for cmd in (demo, sample, memory):
        cmd.add_argument(
            "--pixels",
            type=int,
            choices=range(18),
            default=0,
            help="Bei jedem nichtleeren Bild bis zu 17 helle Pixel ergänzen",
        )
        cmd.add_argument(
            "--near",
            action="store_true",
            help="Zusatzpixel direkt links neben dem verschobenen Cursorfeld platzieren",
        )
        cmd.add_argument(
            "--offset-first",
            type=int,
            default=0,
            help="Erstes Zeichen um ganze µs gegenüber 2.400 µs verschieben",
        )
        cmd.add_argument(
            "--offset-second",
            type=int,
            default=0,
            help="Zweites Zeichen um ganze µs gegenüber 3.600 µs verschieben",
        )
    for cmd in (demo, train, memory):
        cmd.add_argument(
            "--regional",
            action="store_true",
            help="Die Bewegungsvorhersage nur bei örtlicher Aktivität freigeben",
        )
        cmd.add_argument(
            "--question-memory",
            choices=PROFILES,
            help="Frageverbindungen am Ausgang (source) oder am Ziel (target, threshold) begrenzen. Die übrigen Profile ändern bei source die Lernraten. Enthält --continuous.",
        )
        cmd.add_argument(
            "--retina",
            choices=RETINAS,
            help="Bildmessung mit --continuous wählen. supported ergänzt Nachbarschichten, focused die lokale Hemmung, contrast eine Gegenhemmung für ruhende Bilder und edges die Prüfung aus vier Richtungen. Die Varianten mit dual verwenden zwei Messungen. Mit --selective gelten dessen Motorschwellen.",
        )
        cmd.add_argument("--seed", type=int, default=DEFAULT_SEED)
        cmd.add_argument(
            "--buffered",
            action="store_true",
            help="Zeitliche Bündelung vor der Auswahl einschalten, enthält --continuous und ist mit --selective kombinierbar",
        )
        cmd.add_argument(
            "--fragmented",
            action="store_true",
            help="Zeitregion für verteilte Fragebilder und bis zu zwölf frühe Eingänge verwenden, enthält --buffered",
        )
        timing = cmd.add_mutually_exclusive_group()
        timing.add_argument(
            "--full-cue",
            action="store_true",
            help="Zeitregion mit verzögerter Hemmung und längerer Leitung zum Bildspeicher einsetzen. Enthält --fragmented.",
        )
        timing.add_argument(
            "--timing-parts",
            type=int,
            choices=PARTS,
            help="Experimentelle Zeitregion mit 384 erregenden Zellen auf so viele Hemisphären verteilen",
        )
        cmd.add_argument(
            "--timing-bridges",
            type=int,
            choices=range(5),
            help="Kontakte von Nachbarhemisphären je Zelle bei --timing-parts",
        )
        cmd.add_argument(
            "--timing-shape",
            choices=SHAPES,
            help="Gemischte Kontakte, Schichten oder Gruppen innerhalb einer Hemisphäre",
        )
        cmd.add_argument(
            "--timing-learning",
            choices=LEARNING,
            help="Bei --timing-parts beide Kontaktgruppen, nur Eingänge, nur innere Kontakte oder keine lernen lassen",
        )
        cmd.add_argument(
            "--timing-gain",
            type=float,
            choices=GAINS,
            help="Gewicht der hemmenden Ausgänge bei --timing-parts (Standard 0.1)",
        )
        circuit = cmd
        if cmd is not memory:
            circuit = cmd.add_mutually_exclusive_group()
            circuit.add_argument(
                "--regulator",
                action="store_true",
                help="Zusätzliche Region für die Auswahl bei leeren Bildpositionen mitlernen",
            )
            circuit.add_argument(
                "--continuous",
                action="store_true",
                help="Vorhersage, lokale Gewichtsgrenzen und zusätzliche Hemmung beim Üben einschalten",
            )
        circuit.add_argument(
            "--selective",
            action="store_true",
            help="Wie --continuous mit zusätzlicher Begrenzung der Motorverbindungen beim Abruf",
        )
    memory.set_defaults(question_memory="source", seed=31310)
    for cmd in (demo, predict, memory):
        cmd.add_argument(
            "--timing-test",
            choices=CHALLENGES + (INTERRUPTED if cmd is predict else ()),
            help="Nach der RGB-Vorstufe die Elektrodenzeiten streuen und frühe Eingänge auslösen. lead22 verwendet 22 gleichzeitig, split22 zweimal elf.",
        )
    predict.add_argument(
        "--show-timing",
        action="store_true",
        help="Zeige Eingänge, Auslösezeit und Freigabe des ersten Bildfeldes in µs.",
    )
    predict.add_argument(
        "--gate-shift",
        type=float,
        help="Auf einer Messkopie die 32 Auswahlschwellen um diesen Betrag ändern",
    )
    predict.add_argument(
        "--prediction-shift",
        type=float,
        help="Auf einer Messkopie die 32 Vorhersageschwellen um diesen Betrag ändern",
    )
    predict.add_argument(
        "--timing-probe",
        choices=PROBES,
        help="Gelernte Gewichte der Zeitregion auf einer Kopie verschieben, mitteln oder auf Anfangswerte setzen",
    )
    predict.add_argument(
        "--question-cap",
        type=float,
        help="Gewichtssumme pro Frageelektrode auf einer Messkopie begrenzen",
    )
    test.add_argument(
        "--question-cap",
        type=float,
        help="Zusätzlich zur Schwellenprobe eine eigene Kopie mit begrenzten Fragegewichten prüfen, z. B. 1.3",
    )
    for cmd in (predict, resume):
        cmd.add_argument("model", type=Path)
        cmd.add_argument(
            "--input", type=Path, default=Path("-"), help="JSON-Datei oder - für stdin"
        )
    for cmd in (train, resume):
        cmd.add_argument("output", type=Path)
    train.add_argument(
        "--world", type=int, choices=(0, 1), default=0, help="Bedeutung der beiden Fragebilder"
    )
    source = train.add_mutually_exclusive_group()
    train.add_argument(
        "--extra-view",
        action="append",
        default=[],
        choices=VIEWS,
        help="Vor der Übung eine weitere Cursorposition zeigen. Mehrfach verwendbar.",
    )
    for cmd in (lessons, source):
        cmd.add_argument(
            "--questions",
            choices=PAIRS,
            default="wg",
            help="Fragepaar in der Übung. Für --practice das gerasterte zweite Paar angeben.",
        )
    source.add_argument(
        "--input", type=Path, help="Eigene Übungsfolgen und unbeschriftete Vorbilder"
    )
    sample.add_argument(
        "sequence",
        metavar="wim",
        help="Drei Zeichen oder Leerstellen (-). Gerasterte Zeichen sind in allen Ansichten außer move verfügbar.",
    )
    sample.add_argument(
        "--motion", default="111", help="Cursorbewegung für die drei Bilder, z. B. 101"
    )
    sample.add_argument("--dx", type=int, default=0)
    sample.add_argument("--dy", type=int, default=0)
    return p


def tissue(args):
    kwargs = {
        k: value
        for k in ("bridges", "shape", "learning", "gain")
        if (value := getattr(args, "timing_" + k)) is not None
    }
    if args.timing_parts is not None:
        return TimingTissue(args.timing_parts, **kwargs)
    if kwargs:
        raise ValueError("Für Einstellungen der Zeitregion auch --timing-parts angeben.")
    return None


def execute(args):
    if args.action == "hemispheres":
        return hemispheres(
            args.vm_binary or args.binary.with_name("visual_placement"),
            args.seed,
            architecture=args.architecture,
            rule=args.rule,
            neuromodulation=args.neuromodulation,
            native=args.native,
            hemispheres=args.hemispheres,
            sizes=args.hemisphere_sizes,
            bridges=args.bridges,
            layers=args.layers,
            clusters=args.clusters,
        )
    if args.action == "rules":
        return rules(
            args.vm_binary or args.binary.with_name("visual_placement"),
            args.seed,
            architecture=args.architecture,
            rule=args.rule,
            neuromodulation=args.neuromodulation,
        )
    if args.action == "placement":
        return placement(
            args.vm_binary or args.binary.with_name("visual_placement"),
            args.seed,
            architecture=args.architecture,
            view=args.view,
            letter=args.letter,
            reset_release=args.reset_release,
            transfer_cells=args.transfer_cells,
        )
    if args.action == "recall":
        return recall(
            args.binary,
            args.seed,
            questions=args.questions,
            profile=args.question_memory,
            view=args.view,
            motion=args.motion,
            regional=args.regional,
            shift=Shift(args.gate_shift, args.prediction_shift),
            question_cap=args.question_cap,
        )
    timing_tissue = tissue(args) if args.action in ("train", "memory", "demo") else None
    if args.action == "lessons":
        if args.practice is not None:
            if args.alternate or args.offset < 0 or args.blocks <= 0:
                raise ValueError(
                    "Übungsplan ohne Bewegungstausch und mit gültigem Blockbereich angeben."
                )
            plan = curriculum(args.seed, args.world, args.questions, args.practice)
            end = (args.offset + args.blocks) * 48
            if end > len(plan):
                raise ValueError(
                    "Die gewünschten Blöcke reichen über das Ende des Übungsplans hinaus."
                )
            return plan[args.offset * 48 : end]
        return teaching(
            args.seed,
            args.world,
            offset=args.offset,
            blocks=args.blocks,
            alternate=args.alternate,
            questions=args.questions,
        )
    if args.action == "sample":
        return [
            stimulation(
                args.view,
                args.sequence,
                args.motion,
                [(args.dx, args.dy)] * 3,
                delays=(args.offset_first, args.offset_second),
                pixels=args.pixels,
                near=args.near,
            )
        ]
    if args.action == "memory":
        return evaluate(
            args.binary,
            args.seed,
            practice=args.practice,
            questions=args.questions,
            question_memory=args.question_memory,
            regional=args.regional,
            view=args.view,
            motion=args.motion,
            timing_test=args.timing_test,
            retina=args.retina,
            selective=args.selective,
            buffered=args.buffered,
            fragmented=args.fragmented,
            full_cue=args.full_cue,
            timing_tissue=timing_tissue,
            pixels=args.pixels,
            near=args.near,
            delays=(args.offset_first, args.offset_second),
        )
    if args.action == "demo":
        return demonstrate(
            args.binary,
            args.view,
            args.seed,
            args.regulator,
            args.continuous,
            args.selective,
            args.buffered,
            fragmented=args.fragmented,
            full_cue=args.full_cue,
            timing_tissue=timing_tissue,
            timing_test=args.timing_test,
            delays=(args.offset_first, args.offset_second),
            pixels=args.pixels,
            near=args.near,
            retina=args.retina,
            question_memory=args.question_memory,
            regional=args.regional,
        )
    if args.action == "train":
        if args.input:
            if args.extra_view:
                raise ValueError("Bei --input die zusätzlichen Vorbilder in exposure angeben.")
            study = read(args.input)
            if set(study) != {"exposure", "lessons"} or not isinstance(study["exposure"], list):
                raise ValueError("Erwartet werden exposure und lessons.")
            model = Model.fit(
                args.binary,
                args.output,
                args.seed,
                study["lessons"],
                study["exposure"],
                regulator=args.regulator or None,
                continuous=args.continuous or None,
                selective=args.selective,
                buffered=args.buffered or None,
                fragmented=args.fragmented or args.full_cue or timing_tissue is not None,
                full_cue=args.full_cue,
                timing_tissue=timing_tissue,
                retina=args.retina,
                question_memory=args.question_memory,
                regional=args.regional,
            )
            return {
                "model": str(model.folder),
                "lessons": len(study["lessons"]),
                **model.circuit(),
            }
        model = fit_example(
            args.binary,
            args.output,
            args.view,
            args.seed,
            args.world,
            args.regulator,
            args.continuous,
            args.selective,
            args.buffered,
            args.fragmented,
            args.retina,
            full_cue=args.full_cue,
            timing_tissue=timing_tissue,
            questions=args.questions,
            question_memory=args.question_memory,
            regional=args.regional,
            extra_views=args.extra_view,
        )
        return {
            "model": str(model.folder),
            "view": args.view,
            **({"extra_views": args.extra_view} if args.extra_view else {}),
            "lessons": 96,
            "world": args.world,
            **({"questions": args.questions} if args.questions != "wg" else {}),
            **model.circuit(),
            "ports": dict(zip(SIGNS, targets(model.seed, 0), strict=True)),
        }
    model = Model.load(args.model, args.binary)
    if args.action == "flashes":
        updated, counts = model.flashes(args.output, args.mode)
        return {
            "model": str(updated.folder),
            "mode": args.mode,
            "episodes": 96,
            "changes": counts,
            **updated.circuit(),
        }
    items = read(args.input)
    if args.action == "predict":
        shift = None
        if args.gate_shift is not None or args.prediction_shift is not None:
            shift = Shift(args.gate_shift or 0.0, args.prediction_shift or 0.0)
        return model.predict(
            items,
            timing_test=args.timing_test,
            show_timing=args.show_timing,
            shift=shift,
            timing_probe=args.timing_probe,
            question_cap=args.question_cap,
        )
    updated = Model.fit(args.binary, args.output, model.seed, items, [], parent=model)
    return {
        "model": str(updated.folder),
        "lessons": len(items),
        **updated.circuit(),
    }


def main():
    parser = setup()
    args = parser.parse_args()
    try:
        print(json.dumps(execute(args), ensure_ascii=False))
    except (ValueError, TypeError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
