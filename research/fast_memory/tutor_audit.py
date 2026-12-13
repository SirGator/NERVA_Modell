"""Small post-design transfer test with fresh German names, competing subjects and a changed action."""
from itertools import product
from pathlib import Path
import argparse
import json

from . import tutor, reading


def scenarios():
    people = [("Mila","Ben","Hut","Ulm","Dresden","Basel"),
              ("Tom","Luna","Schirm","Bremen","Linz","Erfurt")]
    for roles, first, second, drop, distract in product(people,("fährt","reist"),("fährt","reist"),
                                                       (False,True),(0,2,5)):
        actor, other, item, start, middle, end = roles
        facts = [f"{actor} {first} nach {start}.",f"{actor} nimmt den {item} mit.",
                 f"{actor} {second} nach {middle}."]
        if drop:
            facts.append(f"{actor} legt den {item} ab.")
        facts.append(f"{actor} {first} nach {end}.")
        facts.insert(distract,f"{other} reist nach Essen.")
        questions = [f"Wo ist {actor}?", f"Wo ist der {item}?", f"Wo war der {item} vor {middle}?",
                     f"Wo ist {other}?"]
        expected = [f"{actor} ist in {end}.", f"Der {item} ist in {middle if drop else end}.",
                    f"Vor {middle} war der {item} in {start}.",f"{other} ist in Essen."]
        yield facts+questions, expected


def audit(binary, frozen, example):
    prompts, gold = map(list,zip(*scenarios(),strict=True))
    prompts.insert(0,example)
    gold.insert(0,["Der Schlüssel ist in Köln.","Vor Köln war der Schlüssel in München.",
                   "Lea ist in Lübeck.","Noah ist in Hagen."])
    prompts.append(["Wo ist Tara?"])
    gold.append([None])
    result = tutor.answer_batch(binary,frozen,prompts)
    reading.check(result==gold,"unmatched sentence or ungrounded answer")
    try:
        tutor.compile_story(["Tara wandert nach Ulm.","Wo ist Tara?"],frozen["grammar"])
    except ValueError as exc:
        reading.check("Muster" in str(exc),"unexpected failure")
    else:
        raise ValueError("untrained paraphrase silently accepted")
    return dict(example=result[0],probes=sum(len(r) for r in result[1:-1]),stories=len(result)-2,
                silent=result[-1]==[None],unknown_pattern_rejected=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    parser.add_argument("frozen",type=Path)
    parser.add_argument("story",type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.binary.resolve(), json.loads(args.frozen.read_text()),
                           args.story.read_text().splitlines()),indent=2,ensure_ascii=False))
