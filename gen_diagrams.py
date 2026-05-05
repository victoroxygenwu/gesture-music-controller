"""生成报告所需的图表"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import matplotlib.font_manager as fm
import os

# 设置中文字体
font_path = 'C:/Windows/Fonts/simhei.ttf'
if os.path.exists(font_path):
    fm.fontManager.addfont(font_path)
    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False

os.makedirs('pics', exist_ok=True)

# ========== 图1: 系统整体架构图 ==========
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.set_xlim(0, 10)
ax.set_ylim(0, 5)
ax.axis('off')

modules = [
    {'x': 0.3, 'y': 3.5, 'w': 1.8, 'h': 1.0, 'label': '摄像头\n采集模块', 'color': '#A8D5E5'},
    {'x': 2.8, 'y': 3.5, 'w': 1.8, 'h': 1.0, 'label': '帧预处理\n模块', 'color': '#B8E0B8'},
    {'x': 5.3, 'y': 3.5, 'w': 1.8, 'h': 1.0, 'label': '手部检测\n模块', 'color': '#FFE0B2'},
    {'x': 5.3, 'y': 1.5, 'w': 1.8, 'h': 1.0, 'label': '手势识别\n模块', 'color': '#F8BBD0'},
    {'x': 7.8, 'y': 3.5, 'w': 1.8, 'h': 1.0, 'label': '音乐控制\n模块', 'color': '#D1C4E9'},
    {'x': 7.8, 'y': 1.5, 'w': 1.8, 'h': 1.0, 'label': 'UI渲染\n模块', 'color': '#CFD8DC'},
]

for m in modules:
    rect = FancyBboxPatch((m['x'], m['y']), m['w'], m['h'],
                           boxstyle='round,pad=0.1', facecolor=m['color'],
                           edgecolor='#555', linewidth=1.2)
    ax.add_patch(rect)
    ax.text(m['x']+m['w']/2, m['y']+m['h']/2, m['label'],
            ha='center', va='center', fontsize=10, fontweight='bold')

arrows = [(2.1,4.0,2.8,4.0),(4.6,4.0,5.3,4.0),(6.2,3.5,6.2,2.5),(7.1,2.0,7.8,2.0),(7.1,4.0,7.8,4.0),(8.7,2.5,8.7,3.5)]
for x1,y1,x2,y2 in arrows:
    ax.annotate('', xy=(x2,y2), xytext=(x1,y1), arrowprops=dict(arrowstyle='->', color='#555', lw=1.5))

ax.text(2.45, 4.35, 'RGB帧', ha='center', fontsize=8, color='#666')
ax.text(4.95, 4.35, '关键点', ha='center', fontsize=8, color='#666')
ax.text(6.55, 3.0, '21个', ha='center', fontsize=8, color='#666')
ax.text(7.45, 2.3, '手势', ha='center', fontsize=8, color='#666')

plt.tight_layout()
plt.savefig('pics/architecture.png', dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print('architecture.png done')

# ========== 图2: 手势识别流程图 ==========
fig, ax = plt.subplots(figsize=(8, 9))
ax.set_xlim(0, 8)
ax.set_ylim(0, 10)
ax.axis('off')

flow = [
    {'x':3.5,'y':9.2,'w':1.5,'h':0.6,'label':'输入视频帧','color':'#E3F2FD'},
    {'x':3.5,'y':8.2,'w':1.5,'h':0.6,'label':'镜像翻转+BGR转RGB','color':'#E8F5E9'},
    {'x':3.5,'y':7.1,'w':1.5,'h':0.6,'label':'MediaPipe手部检测','color':'#FFF3E0'},
    {'x':3.5,'y':5.8,'w':1.5,'h':0.8,'label':'检测到手?','color':'#FFECB3','diamond':True},
    {'x':3.5,'y':4.5,'w':1.5,'h':0.6,'label':'提取21个关键点','color':'#F3E5F5'},
    {'x':3.5,'y':3.4,'w':1.5,'h':0.6,'label':'手指伸直状态判断','color':'#FCE4EC'},
    {'x':3.5,'y':2.3,'w':1.5,'h':0.6,'label':'手势分类与方向判断','color':'#FCE4EC'},
    {'x':3.5,'y':1.2,'w':1.5,'h':0.6,'label':'输出手势控制指令','color':'#E8EAF6'},
]

for i, f in enumerate(flow):
    cx = f['x'] + f['w']/2
    cy = f['y'] + f['h']/2
    if f.get('diamond'):
        diamond = plt.Polygon([(cx, f['y']+f['h']),
                                (f['x']+f['w'], cy),
                                (cx, f['y']),
                                (f['x'], cy)],
                               facecolor=f['color'], edgecolor='#555', lw=1.2)
        ax.add_patch(diamond)
        ax.text(cx, cy, f['label'], ha='center', va='center', fontsize=8, fontweight='bold')
    else:
        rect = FancyBboxPatch((f['x'], f['y']), f['w'], f['h'],
                               boxstyle='round,pad=0.08', facecolor=f['color'],
                               edgecolor='#555', lw=1.2)
        ax.add_patch(rect)
        ax.text(cx, cy, f['label'], ha='center', va='center', fontsize=8, fontweight='bold')

# arrows between consecutive boxes
for i in range(len(flow)-1):
    if flow[i].get('diamond'):
        y_start = flow[i]['y']
    else:
        y_start = flow[i]['y']
    y_end = flow[i+1]['y'] + flow[i+1]['h']
    x = flow[i]['x'] + flow[i]['w']/2
    ax.annotate('', xy=(x, y_end+0.02), xytext=(x, y_start-0.02),
                arrowprops=dict(arrowstyle='->', color='#555', lw=1.3))

# No branch from diamond
ax.annotate('', xy=(6.8, 6.2), xytext=(5.1, 6.2),
            arrowprops=dict(arrowstyle='->', color='red', lw=1.2))
ax.text(5.8, 6.35, '否', fontsize=9, color='red')
ax.text(6.9, 6.0, '等待下一帧', fontsize=8, color='#666')
ax.text(4.6, 5.4, '是', fontsize=9, color='green')

plt.tight_layout()
plt.savefig('pics/flowchart.png', dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print('flowchart.png done')

# ========== 图3: 手部21个关键点示意图 ==========
fig, ax = plt.subplots(figsize=(6, 7))
ax.set_xlim(-1, 11)
ax.set_ylim(-1, 13)
ax.axis('off')

hand_points = {
    0: (5, 0.5),
    1: (2.5, 1.5), 2: (1.8, 3.0), 3: (1.5, 4.2), 4: (1.2, 5.2),
    5: (3.5, 2.0), 6: (3.2, 4.0), 7: (3.0, 5.5), 8: (2.8, 7.0),
    9: (5.0, 2.2), 10: (5.0, 4.2), 11: (5.0, 5.8), 12: (5.0, 7.5),
    13: (6.5, 1.8), 14: (6.8, 3.8), 15: (7.0, 5.3), 16: (7.2, 6.8),
    17: (8.0, 1.3), 18: (8.5, 3.0), 19: (8.8, 4.3), 20: (9.0, 5.5),
}

connections = [
    (0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
    (0,9),(9,10),(10,11),(11,12),(0,13),(13,14),(14,15),(15,16),
    (0,17),(17,18),(18,19),(19,20),(5,9),(9,13),(13,17),
]

for s, e in connections:
    x1, y1 = hand_points[s]
    x2, y2 = hand_points[e]
    ax.plot([x1, x2], [y1, y2], 'b-', lw=2, alpha=0.6)

for idx, (x, y) in hand_points.items():
    if idx in [4, 8, 12, 16, 20]:
        ax.plot(x, y, 'ro', markersize=10, zorder=5)
        ax.annotate(str(idx), (x+0.3, y+0.2), fontsize=9, color='red', fontweight='bold')
    elif idx == 0:
        ax.plot(x, y, 'go', markersize=10, zorder=5)
        ax.annotate(str(idx), (x+0.3, y+0.2), fontsize=9, color='green', fontweight='bold')
    else:
        ax.plot(x, y, 'bo', markersize=7, zorder=5)
        ax.annotate(str(idx), (x+0.3, y+0.2), fontsize=8, color='#333')

ax.text(0.3, 5.2, '拇指', fontsize=10, color='red', fontweight='bold')
ax.text(1.5, 7.3, '食指', fontsize=10, color='red', fontweight='bold')
ax.text(4.0, 8.0, '中指', fontsize=10, color='red', fontweight='bold')
ax.text(6.3, 7.1, '无名指', fontsize=10, color='red', fontweight='bold')
ax.text(8.3, 5.8, '小指', fontsize=10, color='red', fontweight='bold')

ax.plot([], [], 'ro', markersize=8, label='指尖 (TIP)')
ax.plot([], [], 'go', markersize=8, label='手腕 (WRIST)')
ax.plot([], [], 'bo', markersize=6, label='关节点')
ax.legend(loc='upper right', fontsize=9)

ax.set_title('MediaPipe Hand Landmarks (21个关键点)', fontsize=12, fontweight='bold', pad=10)
plt.tight_layout()
plt.savefig('pics/hand_landmarks.png', dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print('hand_landmarks.png done')

# ========== 图4: 手势分类示意图 ==========
fig, axes = plt.subplots(2, 3, figsize=(10, 6))
axs = axes.flatten()
gestures = [
    ('张开手掌', '暂停/播放', '#FFCDD2'),
    ('食指向右', '下一首', '#BBDEFB'),
    ('食指向左', '上一首', '#BBDEFB'),
    ('食指向上', '音量+', '#C8E6C9'),
    ('食指向下', '音量-', '#C8E6C9'),
    ('无手势', '待机', '#EEEEEE'),
]
for i, (name, action, color) in enumerate(gestures):
    ax = axs[i]
    rect = FancyBboxPatch((0.1, 0.1), 0.8, 0.8,
                           boxstyle='round,pad=0.05', facecolor=color,
                           edgecolor='#999', lw=1.5, transform=ax.transAxes)
    ax.add_patch(rect)
    ax.text(0.5, 0.62, name, ha='center', va='center', fontsize=12,
            fontweight='bold', transform=ax.transAxes)
    ax.text(0.5, 0.35, action, ha='center', va='center', fontsize=10,
            color='#555', transform=ax.transAxes)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

fig.suptitle('手势定义与音乐控制映射', fontsize=13, fontweight='bold', y=0.98)
plt.tight_layout()
plt.savefig('pics/gesture_mapping.png', dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print('gesture_mapping.png done')
print('All diagrams generated!')
