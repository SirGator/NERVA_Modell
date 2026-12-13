"""Standard-library tests of input separation, auditing and paired language probes."""
from dataclasses import replace
import io
import json
from pathlib import Path
import unittest

from . import answer, data, discourse, evaluate as ev, prefix, second, teach, transfer

HERE = Path(__file__).parent


class Language(unittest.TestCase):
    def test_sentences_and_reset(self):
        rows = list(answer.requests(["Ada ist dort. Wo ist Ada? Wo ist Tom?", "---", "Wo ist Ada?"]))
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[1].sentences,("Ada ist dort.",))
        self.assertEqual(rows[2].sentences,())
        self.assertEqual(rows[0].answer,"")

    def test_unicode_and_punctuation(self):
        words = data.words("Wo ist der Schlu\u0308ssel?")
        self.assertEqual(answer.render(words),"Wo ist der Schlüssel?")
        self.assertEqual(answer.render(["A",",","B",".","C","."]),"A, B. C.")

    def test_no_unclosed_input(self):
        for inputs in (["Kein Ende"],["A."]*129,["A "*129+"?"]):
            with self.assertRaises(ValueError):
                list(answer.requests(inputs))

    def test_answers_are_invisible(self):
        row = data.example("test",8)
        self.assertEqual(row.request(),replace(row,answer="woanders").request())
        self.assertEqual(set(row.request()),{"sentences","question"})

    def test_aliases_not_semantic_slots(self):
        row = data.example("test",16)
        alias = data.example("test",16,rename=True)
        self.assertEqual(ev.signature(row,[]),ev.signature(alias,[]))
        self.assertNotEqual(row.answer,alias.answer)

    def test_splits_disjoint(self):
        sets = [{w for i in range(384) for w in data.names(split,i)} for split in data.SEEDS]
        self.assertEqual(sum(map(len,sets)),len(set().union(*sets)))

    def test_prose_pronouns_without_change_of_question(self):
        for i in range(40):
            a = discourse.narrative("test",i)
            b = discourse.narrative("test",i,explicit=True)
            self.assertNotEqual(a.sentences,b.sentences)
            self.assertEqual((a.question,a.answer),(b.question,b.answer))
            self.assertTrue({"Er","Sie"} & set(ev.entries(a.request())))

    def test_switch_edits_only_one_name(self):
        for n in (3,6,12,24):
            for unchanged in (False,True):
                a,b = prefix.many(5,n,unchanged)
                self.assertEqual(a.question,b.question)
                self.assertEqual(a.answer==b.answer,unchanged)
                self.assertEqual(a.sentences[-1],b.sentences[-1])
                self.assertEqual(sum(x!=y for x,y in zip(data.words(" ".join(a.sentences)),
                                                         data.words(" ".join(b.sentences)),strict=True)),1)

    def test_initial_questions_about_named_location(self):
        for i in range(24):
            row = prefix.early(i)
            name,_,_,city,_ = data.words(row.answer)
            self.assertTrue(any({name,city} <= set(data.words(s)) for s in row.sentences))

    def test_demo_has_no_answers(self):
        rows = list(answer.requests((HERE/"demo.txt").read_text().splitlines()))
        self.assertEqual(len(rows),5)
        self.assertEqual(rows[0].question,rows[-1].question)
        self.assertEqual(sum(x!=y for x,y in zip(rows[0].sentences,rows[-1].sentences,strict=True)),1)


class Marking(unittest.TestCase):
    def test_prompt_excludes_target(self):
        row = next(transfer.cases())[-1]
        self.assertEqual(transfer.prompt_for(row),transfer.prompt_for(replace(row,answer="irrelevant")))

    def test_multi_location_and_unfinished(self):
        row = data.Example((),"Wo?","A ist in Jena. B ist in Kiel.")
        self.assertEqual(transfer.judge(row,["Jena","Kiel"]),dict(exact=False,locations=True))
        for guess in (None,["Kiel","Jena"],["Jena"],["Unbekannt","Jena","Kiel"]):
            self.assertFalse(transfer.judge(row,guess)["locations"])
        row = replace(row,answer="Unbekannt.")
        self.assertFalse(transfer.judge(row,[])["locations"])
        self.assertTrue(transfer.judge(row,["unbekannt"])["locations"])

    def test_new_stories_have_paired_answers(self):
        views = list(second.cases())
        self.assertEqual(len(views),40)
        for start in range(0,40,10):
            for j in range(5):
                row = views[start+j][-1]
                other = views[start+j+5][-1]
                self.assertEqual(row.answer,other.answer)
                self.assertNotEqual(row.sentences,other.sentences)
                places = [w for w in data.words(row.answer) if w.casefold() in second.CITIES]
                self.assertEqual(len(places),2 if j==4 else 1)
                self.assertTrue(set(places) <= set(ev.entries(row.request())))

    def test_lesson_labels_must_be_representable(self):
        model = dict(vocabulary=["<pad>","<rare>","<bos>","<eos>","ist","."])
        row = dict(sentences=["Tina fährt nach Wien."],question="Wo ist Tina?",answer="Bonn.")
        for invalid in [row,dict(row,answer=""),dict(row,role="move"),dict(row,question="Wo")]:
            with self.assertRaises(ValueError):
                teach.lessons(io.StringIO(json.dumps(invalid)),model)
        valid = teach.lessons([json.dumps(dict(row,answer="Wien."))],model)
        self.assertEqual(valid[0].answer,"Wien.")


class Audit(unittest.TestCase):
    def setUp(self):
        self.model = dict(epoch=1,seed=8,vocabulary=["<pad>","<rare>","<bos>","<eos>","."],
                          weights={"topic.weight":[]})
        self.request = dict(sentences=[["A","B"],["Sie","C"]],question=["A","?"])
        self.trace = dict(epoch=1,seed=8,focus=0,bound=True,tokens=["C"],ended=True,
                          links=[[0,1,0,None,False,False,True],[2,3,2,0,True,False,False]],
                          writes=[[0,1,True,False,1],[0,3,True,False,3]],
                          steps=[dict(query=0,first=3,second=3,port=p,strength=.75) for p in (8,3)])

    def test_reuses_prior_address_including_zero(self):
        self.assertEqual(ev.audit(self.request,self.trace,self.model),["C"])

    def test_forged_contact(self):
        self.trace["links"][1][3] = 1
        with self.assertRaisesRegex(ValueError,"antecedent"):
            ev.audit(self.request,self.trace,self.model)

    def test_nonlocal_write_without_contact(self):
        self.trace["links"] = []
        self.request["mode"] = "local"
        with self.assertRaisesRegex(ValueError,"nonlocal"):
            ev.audit(self.request,self.trace,self.model)

    def test_forged_result(self):
        self.trace["tokens"] = ["D"]
        with self.assertRaisesRegex(ValueError,"surface"):
            ev.audit(self.request,self.trace,self.model)

    def test_negative_address(self):
        self.trace["focus"] = -1
        with self.assertRaisesRegex(ValueError,"probe"):
            ev.audit(self.request,self.trace,self.model)

    def test_reject_post_eos(self):
        self.trace["steps"].append(self.trace["steps"][-1].copy())
        with self.assertRaisesRegex(ValueError,"after end"):
            ev.audit(self.request,self.trace,self.model)
