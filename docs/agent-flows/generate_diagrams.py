"""Generate editable SVGs and matching 2x PNGs for the current Agent implementations.

Run from the repository root: python docs/agent-flows/generate_diagrams.py
Only uses Pillow. Source of truth: ServiceAgent/agents/agent_orchestrator.py and tools.py.
"""
from pathlib import Path
from html import escape
import math
import json
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
SCALE = 2
BLUE = '#39769A'
INK = '#243B50'
MUTED = '#60788D'
LIGHT = '#F1F5F8'
BORDER = '#A4B6C5'
PALE = '#EAF3F9'
AMBER = '#A67528'
WARM = '#FBF5E9'
WHITE = '#FFFFFF'
FONT = Path('C:/Windows/Fonts/msyh.ttc')
BOLD = Path('C:/Windows/Fonts/msyhbd.ttc')
if not FONT.exists():
    FONT = Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
if not BOLD.exists():
    BOLD = FONT


class Figure:
    def __init__(self, height=1160):
        self.w, self.h = 1760, height
        self.im = Image.new('RGB', (self.w * SCALE, self.h * SCALE), WHITE)
        self.d = ImageDraw.Draw(self.im)
        self.svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">',
                    '<rect width="100%" height="100%" fill="white"/>']
        self.warnings = []

    def font(self, size, bold=False):
        return ImageFont.truetype(str(BOLD if bold else FONT), round(size * SCALE))

    def width(self, text, size=21, bold=False):
        return self.d.textlength(text, font=self.font(size, bold)) / SCALE

    def rect(self, x, y, w, h, fill=LIGHT, stroke=BORDER, radius=9, dash=False):
        box = (round(x*SCALE), round(y*SCALE), round((x+w)*SCALE), round((y+h)*SCALE))
        self.d.rounded_rectangle(box, radius=round(radius*SCALE), fill=fill, outline=None if dash else stroke, width=2*SCALE)
        ds = ' stroke-dasharray="9 7"' if dash else ''
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{ds}/>')
        if dash:
            self.path([(x+radius,y),(x+w-radius,y)],stroke,1.5,True,False)
            self.path([(x+w,y+radius),(x+w,y+h-radius)],stroke,1.5,True,False)
            self.path([(x+w-radius,y+h),(x+radius,y+h)],stroke,1.5,True,False)
            self.path([(x,y+h-radius),(x,y+radius)],stroke,1.5,True,False)

    def text(self, x, y, text, size=21, color=INK, bold=False, align='left', maxw=None):
        # y is top-aligned in both renderers.
        measured = self.width(text,size,bold)
        if maxw is not None and measured > maxw + .5:
            self.warnings.append(f'Overwide text ({measured:.1f}>{maxw}): {text}')
        left = x - measured/2 if align == 'center' else x - measured if align == 'right' else x
        self.d.text((round(left*SCALE),round(y*SCALE)),text,font=self.font(size,bold),fill=color,anchor='lt')
        anchor = {'left':'start','center':'middle','right':'end'}[align]
        weight = '700' if bold else '400'
        self.svg.append(f'<text x="{x}" y="{y}" dy="0.88em" text-anchor="{anchor}" font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(text)}</text>')

    def lines(self, x, y, lines, size=21, gap=34, color=MUTED, bold=False, align='left', maxw=None):
        for i,line in enumerate(lines):
            self.text(x,y+i*gap,line,size,color,bold,align,maxw)

    def path(self, points, color=BLUE, width=2.5, dash=False, arrow=True):
        p = [(round(x*SCALE),round(y*SCALE)) for x,y in points]
        if dash:
            for (x1,y1),(x2,y2) in zip(p,p[1:]):
                length=math.hypot(x2-x1,y2-y1)
                if not length: continue
                for k in range(0,math.ceil(length),14*SCALE):
                    t0=k/length; t1=min(k+8*SCALE,length)/length
                    self.d.line([(x1+(x2-x1)*t0,y1+(y2-y1)*t0),(x1+(x2-x1)*t1,y1+(y2-y1)*t1)],fill=color,width=max(1,round(width*SCALE)))
        else:
            self.d.line(p,fill=color,width=round(width*SCALE),joint='curve')
        ds=' stroke-dasharray="8 6"' if dash else ''
        pts=' '.join(f'{x},{y}' for x,y in points)
        self.svg.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"{ds}/>')
        if arrow and len(points)>1:
            x,y=points[-1]; px,py=points[-2]
            a=math.atan2(y-py,x-px); n=10
            tri=[(x,y),(x-n*math.cos(a-.4),y-n*math.sin(a-.4)),(x-n*math.cos(a+.4),y-n*math.sin(a+.4))]
            self.d.polygon([(round(xx*SCALE),round(yy*SCALE)) for xx,yy in tri],fill=color)
            s=' '.join(f'{xx:.2f},{yy:.2f}' for xx,yy in tri)
            self.svg.append(f'<polygon points="{s}" fill="{color}"/>')

    def label(self,x,y,text,color=BLUE,size=18):
        w=self.width(text,size)+16
        self.rect(x-8,y-4,w,size+12,WHITE,WHITE,3)
        self.text(x,y,text,size,color)

    def box(self,x,y,w,h,title,lines=(),fill=LIGHT,stroke=BORDER,title_color=INK,size=21,gap=34,center=False):
        self.rect(x,y,w,h,fill,stroke)
        tx=x+w/2 if center else x+22
        align='center' if center else 'left'
        self.text(tx,y+20,title,24,title_color,True,align,w-40)
        self.lines(tx,y+65,lines,size,gap,MUTED,align=align,maxw=w-40)

    def head(self,letter,title,subtitle,mode,bar,columns):
        self.text(40,28,letter,32,BLUE,True)
        self.text(88,24,title,34,INK,True)
        self.text(88,76,subtitle,21,MUTED)
        self.text(1720,36,mode,21,BLUE,True,'right')
        self.path([(40,111),(1720,111)],BORDER,1,False,False)
        self.rect(40,134,1680,65,LIGHT,LIGHT)
        self.text(62,155,bar,22,MUTED,maxw=1636)
        for x,num,title in columns:
            self.text(x,214,f'{num}  {title}',22,MUTED,True)

    def footer(self,note):
        self.path([(40,self.h-69),(1720,self.h-69)],BORDER,1,False,False)
        self.text(40,self.h-49,note,18,MUTED,maxw=1680)
        self.text(1720,self.h-24,'ServiceAgent · 当前代码实现 / 非规划架构',16,MUTED,align='right')

    def save(self,name):
        self.svg.append('</svg>')
        svg='\n'.join(self.svg)
        ET.fromstring(svg)
        (OUT/f'{name}.svg').write_text(svg,encoding='utf-8')
        self.im.save(OUT/f'{name}.png',optimize=True)
        return {'name':name,'width':self.w,'height':self.h,'png_width':self.w*SCALE,'png_height':self.h*SCALE,'warnings':self.warnings}


def native(billing=False):
    f=Figure()
    role='BillingAgent' if billing else 'GeneralAgent'
    title='账单核验与售后说明' if billing else '通用接待与需求澄清'
    f.head('C' if billing else 'A',title,f'{role} · execution_mode = native','原生 Tool Calling',
        '执行约束：最多 3 次模型调用；单次响应可包含多个工具，按顺序执行；业务步骤由提示词引导。',
        [(40,'01','输入与角色上下文'),(395,'02','原生工具调用循环'),(835,'03','工具校验与执行'),(1410,'04','回答与返回')])
    f.box(40,272,300,227,'本轮请求快照',
          ['用户消息 / 背景信息','结构化实体 entities','意图 / 紧急度 / 置信度', '订单号、金额、日期' if billing else '分诊目标 / 澄清模式'],size=20,gap=35)
    f.box(40,548,300,203,'系统提示与角色输入',
          ['账单场景与核验字段' if billing else '接待职责与回答边界', '缺少订单号/金额的提示' if billing else 'answer_or_clarify', '匹配当前角色的 Skills','拼入 system prompt'],size=19,gap=32)
    f.box(40,809,300,171,'执行上限',
          ['最多 3 次 LLM 调用','不是最多 3 个工具','用尽后不追加收尾调用'],fill=LIGHT,size=20,gap=34)
    f.rect(395,272,385,225,BLUE,BLUE)
    f.text(587.5,294,'原生工具调用模型',25,WHITE,True,'center',345)
    f.text(587.5,340,'system + messages + tools',21,WHITE,align='center',maxw=345)
    f.rect(415,381,345,48,WHITE,WHITE,5)
    f.text(587.5,394,'messages.create(...)',22,BLUE,True,'center',325)
    f.text(587.5,454,'返回文本或 tool_use 块',21,WHITE,align='center',maxw=345)
    f.box(395,546,385,111,'响应含 tool_use？',
          ['无：取文本；有：进入工具执行'],size=20)
    f.box(835,365,520,133,'统一工具执行网关',
          ['本 Agent 白名单 + 参数必填 / 类型校验','异常转错误结果；记录每次工具轨迹'],size=20,gap=32)
    f.rect(835,548,520,212,WHITE,BORDER)
    if billing:
        specs=[('check_billing_fields','检查订单号、金额、日期、支付渠道'),('compare_amounts','仅对传入金额作差，不判定重复扣款'),('search_knowledge_base','检索退款 / 发票 / 订阅等政策')]
    else:
        specs=[('inspect_request_context','读取当前请求的意图、实体和紧急度'),('suggest_required_fields','按当前意图返回建议补问字段'),('search_knowledge_base','检索基础问题与业务说明')]
    for i,(tool,desc) in enumerate(specs):
        f.text(857,565+i*64,tool,22,INK,True,maxw=476)
        f.text(857,596+i*64,desc,20,MUTED,maxw=476)
    f.box(1410,272,310,226,'面向用户的回答',
          ['需核验的信息','当前可判断的事实','下一步与时效边界','需人工审核时说明'] if billing else
          ['基础问题的直接回答','信息不足时必要追问','明确下一步与边界','超范围时提出升级建议'],size=20,gap=35)
    f.box(1410,550,310,165,'返回 Orchestrator',
          ['AgentResponse','内容 / 工具轨迹 / 耗时','文本关键词产生升级标记'],size=19,gap=29)
    f.box(1410,790,310,215,'账单能力边界' if billing else '分诊能力边界',
          ['工具不连接支付系统','缺少字段由模型决定追问','字段检查不是强制闸门','实际退款需人工审核'] if billing else
          ['本 Agent 不调用其他 Agent','只生成回答或转接建议','具体路由由编排器负责','升级标记不等于已转人工'],size=19,gap=33)
    f.box(395,861,960,90,'预算耗尽 / 模型异常 → success = false',
          ['由 Orchestrator 尝试 GeneralAgent 降级。'] if billing else ['返回编排器；GeneralAgent 失败不会再次降级到自身。'],
          fill=WARM,stroke=AMBER,title_color=AMBER,size=20)
    f.rect(395,984,960,72,LIGHT,LIGHT)
    guide='场景确认 → 核验字段 → 区分金额 → 处理路径 → 升级判断' if billing else '复述诉求 → 判断范围 → 回答或补问 → 下一步'
    f.text(415,995,'提示词内的业务指导（不是代码强制状态机）',20,INK,True,maxw=920)
    f.text(415,1027,guide,20,MUTED,maxw=920)
    f.path([(340,380),(395,380)])
    f.path([(340,645),(365,645),(365,464),(395,464)])
    f.path([(587,497),(587,546)])
    f.path([(780,581),(808,581),(808,259),(1565,259),(1565,272)])
    f.label(990,244,'无 tool_use → 直接输出文本',size=18)
    f.path([(780,622),(810,622),(810,430),(835,430)])
    f.label(625,670,'有：执行工具',size=18)
    f.path([(1095,498),(1095,548)])
    f.path([(1095,760),(1095,799),(365,799),(365,346),(395,346)])
    f.label(405,775,'tool_result 回灌 messages → 再调用模型',size=19)
    f.path([(1565,498),(1565,550)])
    f.path([(780,647),(818,647),(818,842),(875,842),(875,861)],AMBER,2,True)
    f.label(848,816,'第 3 次仍请求工具 / 调用异常',AMBER,18)
    f.path([(1355,905),(1382,905),(1382,672),(1410,672)],AMBER,2,True)
    f.footer('Trace  工具名 · 输入参数 · 调用/结果状态 · 知识命中 · 来源摘要 · 耗时 · 缓存/重排/降级 · 错误')
    return f.save('03-billing-agent' if billing else '01-general-agent')


def technical():
    f=Figure(1340)
    f.head('B','技术诊断的显式 ReAct 循环','TechnicalAgent · execution_mode = react','JSON ReAct',
        '执行约束：最多 3 个决策步；每步最多 1 个工具；按需增加格式修正和强制收尾调用。',
        [(40,'01','诊断输入'),(380,'02','模型决策与解析'),(900,'03','动作与工具执行'),(1440,'04','输出与降级')])
    f.box(40,272,280,258,'诊断请求快照',
          ['用户消息 / 背景','结构化错误码','运行环境提示','意图与紧急度','角色输入契约'],size=20,gap=34)
    f.box(40,582,280,188,'ReAct 系统提示',
          ['角色职责 + 动态 Skills','文本形式的工具目录','要求 action / final JSON'],size=19,gap=35)
    f.box(40,833,280,238,'诊断与安全边界',
          ['错误码来自本地映射','排障计划是建议步骤','未读取真实后台日志','不执行远程修复','不索要密码或完整密钥'],size=19,gap=33)
    f.rect(380,272,450,170,BLUE,BLUE)
    f.text(605,292,'模型生成决策 JSON',25,WHITE,True,'center',410)
    f.text(605,337,'system + messages（工具目录在文本中）',19,WHITE,align='center',maxw=410)
    f.rect(400,380,410,42,WHITE,WHITE,5)
    f.text(605,391,'messages.create（不传 tools）',21,BLUE,True,'center',390)
    f.box(380,500,450,110,'解析 action / final_answer',
          ['非空 final_answer 优先；否则解析工具与参数'],size=19)
    f.box(380,670,450,110,'格式错误 → 本步额外修正 1 次',
          ['追加格式提示，再调用模型并重新解析'],fill=WARM,stroke=AMBER,title_color=AMBER,size=19)
    f.box(380,868,450,191,'循环终止条件',
          ['正常决策步最多 3 步','同工具同参数的重复请求也占步','达到步数 / 连续 2 次重复 → 收尾','修正与收尾不计入这 3 步'],size=19,gap=31)
    f.box(900,272,470,151,'强制收尾：再调用一次模型',
          ['要求仅输出 final_answer，不再执行工具','若仍返回 action / 格式错误 → 处理失败'],fill=WARM,stroke=AMBER,title_color=AMBER,size=19,gap=32)
    f.box(900,500,470,111,'去重：工具名 + 规范化参数',
          ['重复则不执行，返回错误 Observation'],size=20)
    f.box(900,670,470,111,'统一工具执行网关',
          ['白名单 / 参数校验 / 异常转结果 / Trace'],size=19)
    f.rect(900,850,470,221,WHITE,BORDER)
    specs=[('lookup_error_code','错误码解释与排查方向'),('build_diagnostic_plan','生成低风险排查计划'),('search_knowledge_base','检索技术知识与解决方案')]
    for i,(tool,desc) in enumerate(specs):
        f.text(922,869+i*65,tool,22,INK,True,maxw=426)
        f.text(922,902+i*65,desc,20,MUTED,maxw=426)
    f.box(1440,272,280,258,'最终技术回答',
          ['现象与可能原因','编号排查步骤','如何验证结果','还需补充的信息','必要时建议升级'],size=20,gap=34)
    f.box(1440,594,280,166,'返回 Orchestrator',
          ['AgentResponse','内容 / 轨迹 / 耗时','附 exit_reason'],size=20,gap=32)
    f.box(1440,850,280,221,'解析或执行失败',
          ['success = false','保留已有工具轨迹','返回 Orchestrator','尝试 GeneralAgent 降级'],fill=WARM,stroke=AMBER,title_color=AMBER,size=19,gap=32)
    f.path([(320,348),(380,348)])
    f.path([(320,680),(338,680),(338,407),(380,407)])
    f.path([(605,442),(605,500)])
    f.path([(830,531),(858,531),(858,259),(1580,259),(1580,272)])
    f.label(1030,244,'final_answer → 直接结束',size=18)
    f.path([(830,571),(900,571)])
    f.label(740,620,'action',size=17)
    f.path([(605,610),(605,670)],AMBER,2,True)
    f.label(620,630,'格式不合法',AMBER,18)
    f.path([(830,723),(847,723),(847,398),(830,398)],AMBER,2,True)
    f.path([(605,780),(605,814),(1416,814),(1416,883),(1440,883)],AMBER,2,True)
    f.label(625,789,'修正仍失败：parse_error',AMBER,18)
    f.path([(1135,611),(1135,670)])
    f.label(1150,632,'首次出现的动作',size=18)
    f.path([(1135,781),(1135,850)])
    f.label(1150,828,'执行 1 个工具',size=18)
    f.path([(1370,561),(1397,561),(1397,1121),(353,1121),(353,320),(380,320)])
    f.path([(1370,970),(1397,970)])
    f.label(500,1095,'Observation → messages → 下一步（工具结果 / 异常结果 / 重复请求提示）',size=20)
    f.path([(1135,500),(1135,423)],AMBER,2,True)
    f.label(1148,450,'连续 2 次重复',AMBER,18)
    f.path([(830,954),(878,954),(878,350),(900,350)],AMBER,2,True)
    f.label(905,1147,'达到 3 步或连续重复时，停止工具执行，转强制收尾。',AMBER,20)
    f.path([(1370,335),(1440,335)])
    f.label(1382,303,'有效',size=17)
    f.path([(1370,392),(1424,392),(1424,935),(1440,935)],AMBER,2,True)
    f.path([(1580,530),(1580,594)])
    f.path([(1580,850),(1580,760)],AMBER,2,True)
    f.rect(40,1194,1680,52,LIGHT,LIGHT)
    f.text(62,1209,'与原生 Tool Calling 的关键区别：显式解析 JSON、单动作执行、Observation 回灌、动作去重、格式修正与强制收尾。',21,INK,maxw=1636)
    f.footer('Trace  决策步 step · 工具名 / 参数 / 执行结果 · 知识来源 · 耗时；exit_reason：final_answer / max_steps / duplicate_action / parse_error')
    return f.save('02-technical-agent-react')


def escalation():
    f=Figure()
    f.head('D','人工升级标记与固定交接文本','EscalationAgent · 覆盖 handle()，直接执行确定性逻辑','确定性模板',
        '当前路径：不调用 LLM，不执行工具，不构建动态 Skills 提示；escalate = true 只代表返回升级标记。',
        [(40,'01','请求入口'),(475,'02','字段提取'),(910,'03','固定模板'),(1345,'04','返回结果')])
    f.box(40,285,375,267,'handle(req)',
          ['记录开始时间','stats.total += 1','读取请求中的：','intent / urgency / entities','其余背景不参与模板生成'],size=21,gap=35)
    f.box(475,285,375,267,'确定性提取与序列化',
          ['intent.value，缺省 unknown','urgency.name，缺省 UNKNOWN','entities，缺省空对象','json.dumps(...,','    ensure_ascii=False)'],size=20,gap=35)
    f.box(910,285,375,267,'直接拼接回复文本',
          ['人工升级处理的确认语','升级原因：意图 + 紧急度','已记录信息：实体 JSON','敏感信息保护提示','保守的后续核验说明'],size=21,gap=35)
    f.box(1345,285,375,267,'AgentResponse',
          ['success = true','escalate = true','tools_used = []','content = 固定模板文本','记录成功次数与耗时'],size=21,gap=35)
    for a,b in [(415,475),(850,910),(1285,1345)]:
        f.path([(a,415),(b,415)])
    f.box(1345,610,375,118,'返回 Orchestrator',
          ['供编排层处理升级标记与最终响应'],size=20)
    f.path([(1532,552),(1532,610)])
    f.box(40,643,375,256,'已声明 ≠ 实际执行',
          ['profile 中有角色与工具范围','get_tools() 中也有升级工具','但当前 handle() 没有调用它们','也不会进入 BaseAgent 的','LLM / Tool Calling 循环'],size=20,gap=35)
    f.box(475,643,810,256,'当前实际输出内容',
          ['我已将这个问题标记为人工升级处理。','升级原因：意图=…，紧急度=…','已记录信息：{…}','请不要发送密码、短信验证码或完整支付凭证；','人工客服会根据会话记录继续核验。'],fill=WHITE,size=21,gap=35)
    f.rect(1345,812,375,191,WARM,AMBER,dash=True)
    f.text(1367,834,'真实人工系统：尚未接入',23,AMBER,True,maxw=331)
    f.lines(1367,881,['没有创建实际工单','没有接入人工队列或 Webhook','可在后续版本增加外部交接'],20,33,MUTED,maxw=331)
    f.path([(1532,728),(1532,786)],AMBER,2,True,False)
    f.text(1546,753,'扩展位置',17,AMBER)
    f.path([(1522,778),(1542,798)],AMBER,2,False,False)
    f.path([(1542,778),(1522,798)],AMBER,2,False,False)
    f.rect(40,959,1245,79,LIGHT,LIGHT)
    f.text(62,974,'内部差异：这是一段固定业务逻辑，没有模型决策，也没有动作—观察循环。',23,INK,True,maxw=1201)
    f.text(62,1010,'升级文本不等于真实人工接单；目前的执行结果是“生成说明 + 返回标记”。',21,MUTED,maxw=1201)
    f.footer('统计  请求次数 · 成功次数 · 总耗时；此 handle 不产生工具调用轨迹。蓝色实线：实际流程；琥珀色虚线：异常 / 未接入边界。')
    return f.save('04-escalation-agent')


def gallery(manifest):
    cards=[]
    titles=['01 通用 Agent · 原生 Tool Calling','02 技术 Agent · JSON ReAct','03 账单 Agent · 原生 Tool Calling','04 升级 Agent · 确定性模板']
    for item,title in zip(manifest,titles):
        name=item['name']
        cards.append(f'<section><h2>{title}</h2><p><a href="{name}.svg">SVG 矢量图</a> · <a href="{name}.png">2× PNG</a></p><a href="{name}.svg"><img src="{name}.svg" alt="{title}"></a></section>')
    html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ServiceAgent · 四个 Agent 当前执行流程</title><style>body{margin:0;background:#edf2f6;color:#243b50;font-family:system-ui,"Microsoft YaHei",sans-serif}main{max-width:1760px;margin:auto;padding:32px}h1{font-size:30px}header p{line-height:1.8;color:#60788d}section{background:white;border:1px solid #c8d4de;border-radius:12px;margin:28px 0;padding:20px}h2{font-size:23px;margin:0}a{color:#39769a}img{width:100%;height:auto;display:block}@media print{section{break-inside:avoid;page-break-after:always}body{background:white}main{padding:0}section{border:0;padding:0}}</style><main><header><h1>ServiceAgent · 四个 Agent 当前执行流程</h1><p>根据当前工作区代码绘制。技术 Agent 为 JSON ReAct；通用和账单 Agent 为原生 Tool Calling；升级 Agent 为确定性模板。<br>蓝色实线表示执行或返回；琥珀色虚线表示异常、终止或尚未接入的边界。业务提示词不等同于代码强制状态机。</p></header>'''+''.join(cards)+'</main></html>'
    (OUT/'index.html').write_text(html,encoding='utf-8')
    thumbs=[]
    for item in manifest:
        im=Image.open(OUT/(item['name']+'.png'))
        im.thumbnail((1173,893),Image.Resampling.LANCZOS)
        thumbs.append(im)
    sheet=Image.new('RGB',(2406,1846),'#E8EEF3')
    for im,(x,y) in zip(thumbs,[(20,20),(1213,20),(20,943),(1213,943)]):
        sheet.paste(im,(x,y))
    sheet.save(OUT/'00-overview.png',optimize=True)


if __name__=='__main__':
    manifest=[native(False),technical(),native(True),escalation()]
    gallery(manifest)
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    warnings=[w for item in manifest for w in item['warnings']]
    print(json.dumps({'output':str(OUT),'figures':len(manifest),'text_width_warnings':warnings},ensure_ascii=False,indent=2))
    if warnings:
        raise SystemExit(1)
