"""
Prakriya Engine Base Class for Panini Sutras

Takes in a list of Sutras, and executes them on a bunch of inputs

Inputs are provided at prakRti + pratyayas level. A list of such combinations
is provided. (ie: this is post karaka assignment and pratyaya selection).
For each future pada (prakRti + pratyayas), rules are executed, and output
padas are generated. Then, further rules are run on the padas themselves to
produce a vakya.

@author: kmadathil
"""

from abc import abstractmethod
from sanskrit_parser.generator.sutra import GlobalDomains
from sanskrit_parser.generator.paninian_object import PaninianObject
from copy import deepcopy, copy
import logging
logger = logging.getLogger(__name__)


class PrakriyaVakya(object):
    """
    Prakriya Vakya class

    Start with associated prakriti + pratyayas
    Assemble into padas
    Handle Pratyaya/String Agama / Lopa

    Inputs:
        v = list.
        Elements of v can be PaninianObjects or
            lists thereof
    Internal storage:
            - List of lists of PaninianObject objects
    """
    def __init__(self, v):
        # Deepcopy is required because we add tags to objects
        # during prakriya, and we do not want predefined objects getting
        # tags.
        self.v = deepcopy(list(v))

    def need_hierarchy_at(self, ix):
        return not _isScalar(self.v[ix])

    def copy_replace_at(self, ix, r):
        vc = PrakriyaVakya(self.v)
        # As above, deepcopy to prevent predefined objects getting tags
        vc.v[ix] = deepcopy(r)
        return vc

    def copy_insert_at(self, ix, r):
        vc = PrakriyaVakya(self.v)
        # As above, deepcopy to prevent predefined objects getting tags
        vc.v.insert(ix, deepcopy(r))
        return vc

    def replace_at(self, ix, r):
        # As above, deepcopy to prevent predefined objects getting tags
        self.v[ix] = deepcopy(r)
        return self

    def insert_at(self, ix, r):
        # As above, deepcopy to prevent predefined objects getting tags
        self.v.insert(ix, deepcopy(r))
        return self
    
    def delete_at(self, ix):
        self.v.pop(ix)
        return self
    
    def __getitem__(self, ix):
        return self.v[ix]

    def __len__(self):
        return len(self.v)

    def __print__(self):
        return [str(x) for x in self.v]

    def __repr__(self):
        return str([str(x) for x in self.v])


class PrakriyaBase(object):
    """
    Prakriya Base Class

    Inputs:
       sutra_list: list of Sutra objects
       inputs    : PrakriyaVakya object
    """
    def __init__(self, sutra_list, inputs):
        self.sutra_list = sutra_list
        self.pre_inputs = deepcopy(inputs)
        self.inputs = copy(inputs)
        self.outputs = None
        self.tree = PrakriyaTree()

    def output(self, copy=False):
        if copy:
            return deepcopy(self.outputs)
        else:
            return self.outputs

    def dict(self):
        return self.tree.dict()

    @abstractmethod
    def execute(self):
        pass

    @abstractmethod
    def describe(self, tag_display=False):
        pass

    @abstractmethod
    def name(self):
        pass
    
class HierPrakriya(PrakriyaBase):
    """
    Prakriya Class

    Inputs:
       sutra_list: list of Sutra objects
       inputs    : PrakriyaVakya object
    """
    def __init__(self, sutra_list, inputs):
        super().__init__(sutra_list, inputs)
        self.hier_prakriyas = []
        self.need_hier = False
        # List of alternatives
        # Used only in hierarchy is needed
        self.hier_inputs = [self.inputs]
        # Assmeble hierarchical prakriya outputs into a single list
        self.hier_outputs = [[] for x in self.inputs]
        # Scan inputs for hierarchical prakriya needs
        for ix in range(len(self.inputs)):
            if self.inputs.need_hierarchy_at(ix):
                self.need_hier = True
                # hierarchy needed here
                hp = HierPrakriya(sutra_list,
                                  PrakriyaVakya(self.inputs[ix]))
                self.hier_prakriyas.append(hp)
                # This will execute hierarchically as needed
                hp.execute()
                hpo = hp.output()
                self.hier_outputs[ix] = hpo  # accumulate hierarchical outputs
        if self.need_hier:
            for ix, ol in enumerate(self.hier_outputs):
                if ol != []:  # Hierarchy exists here
                    tmpl = []
                    # For each alternate output
                    for o in ol:
                        hobj = PaninianObject.join_objects([o])
                        # Assemble exploded list with each input
                        # replaced by multiple alternates at this
                        # index
                        for i in self.hier_inputs:
                            tmpl.append(i.copy_replace_at(ix, hobj))
                    # Replace input list with exploded list
                    # Explosion at position ix is now dealt with
                    self.hier_inputs = tmpl
                    logger.debug(f"Hier inputs after expl {ix}: {self.hier_inputs}")
            # At the end of the loop above self.hier_inputs has been fully exploded
            for i in self.hier_inputs:
                _n = PrakriyaNode(i, i, "Prakriya Hierarchical Start")
                self.tree.add_node(_n, root=True)
        else:
            _n = PrakriyaNode(self.inputs, self.inputs, "Prakriya Start")
            self.tree.add_node(_n, root=True)

        self.outputs = []
        self.domains = GlobalDomains()
        self.disabled_sutras = []
        # Sliding window counter
        self.windowIdx = 0
        # Set to True to capture per-step evaluation data (opt-in; slower)
        self._capture_eval = False

    # pUrvaparanityAntaraNgApavAdAnamuttarottaraM balIyaH
    def sutra_priority(self, sutras: list):
        _dbg = logger.isEnabledFor(logging.DEBUG)

        def _winner(s1, s2):
            if _dbg:
                logger.debug(f"{s1} overrides {s1.overrides}")
                logger.debug(f"{s2} overrides {s2.overrides}")
            # Apavada
            if (s2.overrides is not None) and (s1.aps in s2.overrides):
                if _dbg:
                    logger.debug(f"{s2} overrides {s1}")
                return s2
            elif (s1.overrides is not None) and (s2.aps in s1.overrides):
                if _dbg:
                    logger.debug(f"{s1} overrides {s2}")
                return s1
            # Nitya
            # Antaranga
            elif (s1.bahiranga < s2.bahiranga):
                if _dbg:
                    logger.debug(f"{s1} antaranga {s2}")
                return s1
            elif (s2.bahiranga < s1.bahiranga):
                if _dbg:
                    logger.debug(f"{s2} antaranga {s1}")
                return s2
            # samjYA before 1.4.2 vipratizeDe param kAryam
            elif (s1._aps_num < 14000) or (s2._aps_num < 14000):
                if _dbg:
                    logger.debug(f"SaMjYA, lower of {s1} {s2}")
                if s1._aps_num < s2._aps_num:
                    return s1
                else:
                    return s2
            # Also handles if one sutra is spsp and one tp
            elif (s1._aps_num > 82000) or (s2._aps_num > 82000):
                if _dbg:
                    logger.debug(f"Tripadi, lower of {s1} {s2}")
                if s1._aps_num < s2._aps_num:
                    return s1
                else:
                    return s2
            else:
                # Para > purva
                if _dbg:
                    logger.debug(f"Sapadasaptapadi, higher of {s1} {s2}")
                if s1._aps_num > s2._aps_num:
                    return s1
                else:
                    return s2
        _s = sutras
        w = _s[0]
        for s in _s[1:]:
            w = _winner(w, s)
        return w

    def sutra_priority_detail(self, sutras: list):
        """Like sutra_priority but returns (winner, trace) for display.
        trace entries: {"s1": aps, "s2": aps, "winner": aps, "reason": str}
        """
        if len(sutras) <= 1:
            return (sutras[0] if sutras else None), []
        trace = []

        def _winner_reason(s1, s2):
            if (s2.overrides is not None) and (s1.aps in s2.overrides):
                return s2, f"apavāda: {s2.aps} overrides {s1.aps}"
            elif (s1.overrides is not None) and (s2.aps in s1.overrides):
                return s1, f"apavāda: {s1.aps} overrides {s2.aps}"
            elif s1.bahiranga < s2.bahiranga:
                return s1, f"antaraṅga: {s1.aps} (score {s1.bahiranga}) beats {s2.aps}"
            elif s2.bahiranga < s1.bahiranga:
                return s2, f"antaraṅga: {s2.aps} (score {s2.bahiranga}) beats {s1.aps}"
            elif (s1._aps_num < 14000) or (s2._aps_num < 14000):
                w = s1 if s1._aps_num < s2._aps_num else s2
                return w, f"saṃjñā: lower APS wins ({w.aps})"
            elif (s1._aps_num > 82000) or (s2._aps_num > 82000):
                w = s1 if s1._aps_num < s2._aps_num else s2
                return w, f"tripadī: lower APS wins ({w.aps})"
            else:
                w = s1 if s1._aps_num > s2._aps_num else s2
                return w, f"para-pūrva: higher APS wins ({w.aps})"

        w = sutras[0]
        for s in sutras[1:]:
            winner, reason = _winner_reason(w, s)
            trace.append({"s1": w.aps, "s2": s.aps, "winner": winner.aps, "reason": reason})
            w = winner
        return w, trace

    def view(self, s, node, ix=0):
        """
        Current view as seen by sutra s

        """
        # Wrapper for special "siddha" situations
        def _special_siddha(a1, a2):
            # zqutva is siddha for q lopa
            if (int(a1) == 84041) and (a2 == 83013):   # Int gets both the branches
                return True
            # q, r lopa siddha for purvadirgha
            elif ((a1 == 83013) or (a1 == 83014)) and (a2 == 63111):
                return True
            else:
                return False

        if s is not None:
            aps_num = s._aps_num
        else:
            aps_num = 0
        # Default view
        _l = self.inputs
        if node is None:
            # logger.debug(f"View {l} {node}")
            return _l
        if aps_num < 82000:
            # FIXME: Only Sapadasaptapadi implemented.
            # Need to implement asiddhavat, zutvatokorasiddhaH
            # Can see the entire sapadasaptapadi
            _n = node
            while (self.tree.parent[_n] is not None) and \
                  ((_n.sutra._aps_num > 82000)
                   and not _special_siddha(_n.sutra._aps_num, aps_num)):
                _n = self.tree.parent[_n]
            _l = _n.outputs
        else:
            # Asiddha
            # Can see all outputs of sutras less than oneself
            _n = node
            while (self.tree.parent[_n] is not None) and \
                  ((_n.sutra._aps_num > aps_num)
                   and not _special_siddha(_n.sutra._aps_num, aps_num)):
                _n = self.tree.parent[_n]
            _l = _n.outputs
        if ix > (len(_l)-2):
            # Someone has inserted something this sutra can't see
            logger.debug(f"Unseen insertion? {s} {_l} {ix}")
            ix = len(_l) - 2
        return _l[ix:ix+2]

    def _eval_sutras_at_window(self, node, ix):
        """Non-mutating evaluation pass. Returns {"sutras": [...], "priority_trace": [...]}."""
        records = []
        triggered = []
        for s in self.sutra_list:
            disabled = s.aps in node.outputs[ix].disabled_sutras
            disabled_by = node.outputs[ix].disabled_by.get(s.aps) if disabled else None
            domain_pass = s.isInDomain(self.domains) if not disabled else None
            if not disabled and domain_pass:
                cond_pass, cond_detail = s.evalConditionDetail(*self.view(s, node, ix))
            else:
                cond_pass, cond_detail = None, []
            dev = s.name.devanagari() if not isinstance(s.name, str) else s.name
            records.append({
                "aps": s.aps,
                "dev": dev,
                "disabled": disabled,
                "disabled_by": disabled_by,
                "domain_pass": domain_pass,
                "condition_pass": cond_pass,
                "condition_detail": cond_detail,
            })
            if cond_pass:
                triggered.append(s)
        _, priority_trace = self.sutra_priority_detail(triggered) if len(triggered) > 1 else (None, [])
        return {"sutras": records, "priority_trace": priority_trace}

    def _exec_single(self, node):
        _dbg = logger.isEnabledFor(logging.DEBUG)
        l = self.sutra_list  # noqa: E741
        # Sliding window, check from left
        for ix in range(len(node.outputs)-1):
            if _dbg:
                logger.debug(f"Disabled Sutras at window {ix} {[s for s in node.outputs[ix].disabled_sutras]}")
            triggered = []
            triggered = [s for s in l if ((s.aps not in node.outputs[ix].disabled_sutras)
                                          and s.isInDomain(self.domains) and s.isTriggered(*self.view(s, node, ix)))]
            # Break at first index from left where trigger occurs
            if triggered:
                _ix = ix
                break
        if _dbg:
            logger.debug(f"I [{node.id}]: {node.outputs}  tags: {[set(_r.tags) for _r in node.outputs]}")
        if triggered:
            ix = _ix
            if _dbg:
                logger.debug(f"Triggered at window {ix}: {[str(t) for t in triggered]}")
            s = self.sutra_priority(triggered)
            v = self.view(s, node, ix)
            if _dbg:
                logger.debug(f"Sutra {s} View {v} Disabled: {[s for s in v[0].disabled_sutras]}")
            assert s.aps not in v[0].disabled_sutras
            # Transformation
            r = s.operate(*v)
            r0 = r[0]
            v0 = v[0]
            # State update
            r = s.update(*v, *r)
            r = s.insert(*v, *r)
            # Insertion - hierarchical prakriya
            for i in [0, 1]:
                if not _isScalar(r[i]):
                    logger.debug(f"Insertion hier prakriya for {r[i]}")
                    # need hierarchy here if we get list back
                    # hierarchy needed here
                    hp = HierPrakriya(self.sutra_list,
                                      PrakriyaVakya(r[i]))
                    # This will execute hierarchically as needed
                    hp.execute()
                    hpo = hp.output()
                    logger.debug(f"Hier output for r[{i}] {hpo}")
                    assert len(hpo)==1, f"Unexpected multiple output {hpo} for insertion hier prakriya"
                    # Don't use join_object, since this is not a promotion but a replacement
                    r[i] = r[i][i]  # Appropriate sub-object for insertion
                    r[i].update("".join([o.canonical() for o in hpo[0]]))
                    
            if _dbg:
                logger.debug(f"Op result [{s.aps}]: {r}  tags: {[sorted(_r.tags) for _r in r]}")
            
            
            # Sutras that run disable not only themselves but the utsargas they override  from running again by the
            # pariBAzA "lakzye lakzaRaM sakfdeva pravartate" read with the traditional concept of ekavAkyatvam

            # Using sutra id in the disabled list to get round paninian object deepcopy
            r0.disabled_sutras.append(s.aps)
            r0.disabled_by[s.aps] = s.aps  # fired — disabled itself
            if s.optional:
                # Prevent optional sutra from executing on the same node again
                v0.disabled_sutras.append(s.aps)
                v0.disabled_by[s.aps] = s.aps
            # Overridden sutras disabled
            if s.overrides is not None:
                for so in l:
                    if so.aps in s.overrides:
                        r0.disabled_sutras.append(so.aps)
                        r0.disabled_by[so.aps] = s.aps  # disabled by overriding sutra
                        if s.optional:
                            # Prevent optional sutra's overridden sutras from executing on the same node again
                            v0.disabled_sutras.append(so.aps)
                            v0.disabled_by[so.aps] = s.aps
                        if _dbg:
                            logger.debug(f"Disabling overriden {so}")
            # FIXME: disable sutras for AkaqArAdekA saMjYA

            if _dbg:
                logger.debug(f"O [{s.aps}]: {r}  tags: {[set(_r.tags) for _r in r]}  disabled: {[list(_r.disabled_sutras) for _r in r]}")

                    
            # Update Prakriya Tree
            # Craft inputs and outputs based on viewed inputs
            # And generated outputs
            pnv = node.outputs.copy_replace_at(ix, v[0]).copy_replace_at(ix+1, v[1])
            pnr = node.outputs.copy_replace_at(ix, r[0]).copy_replace_at(ix+1, r[1])
            if len(r) > 2:
                for i in range(len(r)-2):
                    pnr = pnr.copy_insert_at(ix+i+2, r[i+2])
            eval_log = self._eval_sutras_at_window(node, ix) if self._capture_eval else None
            _ps = PrakriyaNode(pnv, pnr, s, ix, [t for t in triggered if t != s], eval_log=eval_log)
            logger.debug(f'O Node: {_ps.id} [{s.aps}]')
            if node is not None:
                self.tree.add_child(node, _ps, opt=s.optional)
            else:
                self.tree.add_node(_ps, root=True)
            return r
        else:
            logger.debug(f"Domain {self.domains.active_domain()} - Nothing triggered")
            return False

    def _exec_all_domains(self, node):
        for d in ["saMjYA", "prakfti", "pratyaya", "aNga", "standard", "pada", "saMhitA"]:
            self.domains.set_domain(d)
            logger.debug(f'Global Domain Set to: {d}')
            r = self._exec_single(node)
            if r:
                return r
        # Only if nothing ever triggered
        return False

    def execute(self):
        if self.need_hier:
            logger.debug(f"Input: {self.hier_inputs}")
        else:
            logger.debug(f"Input: {self.inputs}")
        done = []
        act = False
        # Initial run on input
        for r in self.tree.get_root():
            _act = self._exec_all_domains(r)
            act = act or _act
        if (act):
            # Iterate over leaves if something triggered
            while (act):
                act = False
                for n in self.tree.get_leaves():
                    if n not in done:
                        res = self._exec_all_domains(n)
                        if not res:
                            done.append(n)
                        else:
                            act = True
            for n in self.tree.get_leaves():
                assert n in done
                self.outputs.append(n.outputs)
        else:
            # Nothing triggered
            logger.debug("Nothing Triggered - Passthrough")
            for n in self.tree.get_root():
                self.outputs.append(n.outputs)
        r = self.outputs
        logger.debug(f"Final Result: {r}\n")
        return r

    def describe(self, indent="  ", tag_display=False):
        slp1 = "".join(str(x) for x in self.inputs.v)
        print(f"\n{indent}\u2500\u2500\u2500 Prakriya: {slp1}")
        for h in self.hier_prakriyas:
            print(f"{indent}  \u250c Hierarchical Prakriya:")
            h.describe(indent=indent + "  \u2502 ", tag_display=tag_display)
            print(f"{indent}  \u2514\u2500")
        self.tree.describe(indent=indent, tag_display=tag_display)
        outputs = ["".join(str(x) for x in y) for y in self.outputs]
        print(f"{indent}Output: {'  |  '.join(outputs)}\n")

    def name(self):
        return "Hierarchical Prakriya"


_node_id = 0


class PrakriyaNode(object):
    """
    Prakriya History Node

    Inputs
        inputs : list of Paninian Objects
        outputs: list of Paninian Objects
       sutra_id: id for triggered sutra
    other_sutras: sutras that were triggered, but did not win.
    """
    def __init__(self, inputs, outputs, sutra, ix=0, other_sutras=[], eval_log=None):
        global _node_id
        self.id = _node_id
        _node_id = _node_id+1
        self.inputs = inputs
        self.outputs = outputs
        self.sutra = sutra
        self.other_sutras = other_sutras
        self.index = ix
        self.eval_log = eval_log
        # Inner prakriyas run by this step (an inserted augment resolving in place)
        self.inner_prakriyas = []

    def __str__(self):
        return f"{self.id} {self.sutra} {self.inputs} {self.index}-> {self.outputs}"

    # id is globally unique per node, and __str__ embeds it, so equality by id
    # matches the old str-based equality while keeping dict lookups O(1).
    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        return isinstance(other, PrakriyaNode) and self.id == other.id

    def __ne__(self, other):
        return not self.__eq__(other)

    def describe(self, step=None, indent="  ", hier_map=None, tag_display=False):
        step_label = f"Step {step:2d}" if step is not None else "     "
        if isinstance(self.sutra, str):
            sutra_label = f"\u27e8{self.sutra}\u27e9"
        elif self.sutra.aps == "0.0.0":
            sutra_label = "\u27e8samhit\u0101 merge\u27e9"
        else:
            dev  = self.sutra.name.devanagari()
            slp1 = str(self.sutra.name)
            sutra_label = f"[{self.sutra.aps}  {dev}  ({slp1})]"
            if self.sutra.optional:
                sutra_label += " *"
        # Extract window pair — keep objects for Devanagari glosses
        ix = self.index
        in_l_obj  = self.inputs[ix]    if ix     < len(self.inputs)  else None
        in_r_obj  = self.inputs[ix+1]  if ix + 1 < len(self.inputs)  else None
        out_l_obj = self.outputs[ix]   if ix     < len(self.outputs) else None
        out_r_obj = self.outputs[ix+1] if ix + 1 < len(self.outputs) else None
        l_in  = str(in_l_obj)  if in_l_obj  is not None else ""
        r_in  = str(in_r_obj)  if in_r_obj  is not None else ""
        l_out = str(out_l_obj) if out_l_obj is not None else ""
        r_out = str(out_r_obj) if out_r_obj is not None else ""
        dl_in  = in_l_obj.devanagari()  if in_l_obj  is not None else ""
        dr_in  = in_r_obj.devanagari()  if in_r_obj  is not None else ""
        dl_out = out_l_obj.devanagari() if out_l_obj is not None else ""
        dr_out = out_r_obj.devanagari() if out_r_obj is not None else ""
        changed  = (l_in != l_out) or (r_in != r_out)
        pair_in  = f"{l_in} | {r_in}"
        pair_out = f"{l_out} | {r_out}"
        dev_in   = f"{dl_in} | {dr_in}"
        dev_out  = f"{dl_out} | {dr_out}"
        if changed:
            change_str = f"{dev_in}  \u2192  {dev_out}  ({pair_in}  \u2192  {pair_out})"
        else:
            change_str = f"{dev_in}  (no change)  ({pair_in})"
        print(f"{indent}{step_label}  {sutra_label}")
        # Context line: full compound with window highlighted (only when > 2 objects)
        n_in = len(self.inputs)
        if n_in > 2:
            def _obj_dev(obj):
                if obj is None:
                    return ""
                if isinstance(obj, list):
                    return " ".join(o.devanagari() for o in obj if hasattr(o, 'devanagari'))
                # Skip sentence-boundary / zero-form markers (avasāna = ".")
                slp1 = str(obj)
                if not slp1.strip('.'):
                    return ""
                return obj.devanagari() if hasattr(obj, 'devanagari') else slp1
            parts_before = [d for i in range(ix)          if (d := _obj_dev(self.inputs[i]))]
            parts_after  = [d for i in range(min(ix + 2, n_in), n_in) if (d := _obj_dev(self.inputs[i]))]
            before_str = " \u2502 ".join(parts_before) + "  " if parts_before else ""
            after_str  = "  " + " \u2502 ".join(parts_after) if parts_after else ""
            if before_str or after_str:
                print(f"{indent}           context: {before_str}\u00ab{dl_in} | {dr_in}\u00bb{after_str}")
        print(f"{indent}           {change_str}")
        if self.other_sutras:
            others = ",  ".join(
                f"[{s.aps}  {s.name.devanagari()}]" for s in self.other_sutras
            )
            print(f"{indent}           \u21b3 also triggered: {others}")
        if tag_display:
            def _obj_tags(obj, label):
                if obj is not None:
                    tags = sorted(obj.tags) if obj.tags else []
                    its = sorted(obj.its) if getattr(obj, 'its', []) else []
                    tags_str = ', '.join(tags) if tags else 'none'
                    its_str = ', '.join(its) if its else 'none'
                    print(f"{indent}           {label}: tags={{{tags_str}}} its={{{its_str}}}")
            _obj_tags(in_l_obj, "in  l")
            _obj_tags(in_r_obj, "in  r")
            _obj_tags(out_l_obj, "out l")
            _obj_tags(out_r_obj, "out r")
        # Inline hierarchical prakriyas triggered by this step
        if hier_map and not isinstance(self.sutra, str) and self.sutra.aps in hier_map:
            for hp in hier_map[self.sutra.aps]:
                print(f"{indent}           \u250c Hierarchical Prakriya:")
                hp.describe(indent=indent + "           \u2502 ", tag_display=tag_display)
                print(f"{indent}           \u2514\u2500")

    def dict(self):
        return {
            'id': self.id,
            'sutra': str(self.sutra),
            'inputs': self.inputs,
            'outputs': self.outputs,
            'window': self.index,
            'other_sutras': [str(s) for s in self.other_sutras]
            }


class PrakriyaTree(object):
    """
    Prakriya Tree: Tree of PrakriyaNodes
    """
    def __init__(self, node=None):
        self.children = {}
        self.parent = {}
        self.leaves = []
        self.roots = []
        if node is not None:
            self.add_node(node)

    def add_node(self, node, root=False):
        self.children[node] = []
        self.leaves.append(node)
        if root:
            self.parent[node] = None
            self.roots.append(node)

    def get_leaves(self):
        return self.leaves

    def get_root(self):
        return self.roots

    def add_child(self, node, c, opt=False):
        self.children[node].append(c)
        assert (c not in self.parent), f"Duplicated {c}, hash{c}"
        self.parent[c] = node
        if c not in self.children:
            self.add_node(c)
        if (not opt) and (node in self.leaves):
            self.leaves.remove(node)

    def get_eval_logs_dfs(self):
        """Return eval_logs in DFS order matching describe() step numbering."""
        result = []

        def _collect(n):
            result.append(n.eval_log)
            for c in self.children[n]:
                _collect(c)

        for r in self.roots:
            _collect(r)
        return result

    def describe(self, indent="  ", hier_map=None, tag_display=False):
        step = [0]

        def _leaf_output_dev(n):
            cur = n
            while self.children.get(cur):
                cur = self.children[cur][0]
            parts = []
            for i in range(len(cur.outputs)):
                obj = cur.outputs[i]
                s = str(obj)
                if not s.strip('.'):
                    continue
                parts.append(obj.devanagari() if hasattr(obj, 'devanagari') else s)
            return "".join(parts)

        def _branch_line(idx, total, dev_form):
            print(f"{indent}~ branch {idx}/{total}  \u2192  {dev_form}")

        def _desc(n, branch_info=None):
            if branch_info:
                _branch_line(*branch_info)
            step[0] += 1
            n.describe(step=step[0], indent=indent, hier_map=hier_map, tag_display=tag_display)
            children = self.children[n]
            if len(children) > 1:
                total = len(children)
                for i, c in enumerate(children):
                    _desc(c, branch_info=(i + 1, total, _leaf_output_dev(c)))
            elif children:
                _desc(children[0])

        roots = self.roots
        if len(roots) > 1:
            total = len(roots)
            for i, r in enumerate(roots):
                _branch_line(i + 1, total, _leaf_output_dev(r))
                _desc(r)
        else:
            for r in roots:
                _desc(r)

    def dict(self):
        def _dict(n):
            d = n.dict()
            d['children'] = [_dict(c) for c in self.children[n]]
            return d
        return {
            'root': _dict(self.roots[0])
            }


def _isScalar(x):
    # We do not expect np arrays or other funky nonscalars here
    return not (isinstance(x, list) or isinstance(x, tuple))


if __name__ == "__main__":
    from sanskrit_parser.generator.pratyaya import *   # noqa: F401, F403
    from sanskrit_parser.generator.dhatu import *   # noqa: F401, F403
    from sanskrit_parser import enable_console_logger
    from sandhi_yaml import sutra_list
    from argparse import ArgumentParser

    def getArgs():
        """
          Argparse routine.
          Returns args variable
        """
        # Parser Setup
        parser = ArgumentParser(description='Prakriya Utility')
        # Input Encoding (autodetect by default)
        parser.add_argument('inputs', type=str, nargs="*",
                            default=None)
        return parser.parse_args()

    def main(args):
        enable_console_logger()
        p = Prakriya(sutra_list, PrakriyaVakya(args.inputs))
        p.execute()
        p.describe

    main(getArgs())
