import json
import os
import random
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = 'dorm_food_secret_key_change_in_production'

# ========== 后端逻辑类 ==========
class DormLotterySystem:
    def __init__(self, storage_file='data.json'):
        self.storage_file = storage_file
        self.data = self._load_data()

    def _load_data(self):
        if os.path.exists(self.storage_file):
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def _save_data(self):
        with open(self.storage_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def get_queue_key(self, participants):
        return ",".join(sorted(participants))

    def check_status(self, participants):
        key = self.get_queue_key(participants)
        if key not in self.data:
            self.data[key] = {"done_list": [], "round": 1}
            self._save_data()
        
        record = self.data[key]
        candidates = list(set(participants) - set(record['done_list']))
        
        if not candidates:  # Reset logic
            record['round'] += 1
            record['done_list'] = []
            self._save_data()
            return list(participants), [], record['round']
            
        return candidates, record['done_list'], record['round']

    def get_all_queues(self):
        """获取所有队列的状态信息"""
        queues = []
        for key, record in self.data.items():
            participants = key.split(',')
            done_count = len(record['done_list'])
            total = len(participants)
            queues.append({
                'key': key,
                'participants': participants,
                'round': record['round'],
                'done_count': done_count,
                'total': total,
                'progress_percent': int((done_count / total) * 100) if total > 0 else 0,
                'candidates_left': total - done_count
            })
        return queues

    def pick_winner(self, participants):
        candidates, done_list, round_num = self.check_status(participants)
        winner = random.choice(candidates)
        key = self.get_queue_key(participants)
        self.data[key]['done_list'].append(winner)
        self._save_data()
        
        # 计算下一个候选人(如果有)
        remaining = [c for c in candidates if c != winner]
        next_up = remaining[0] if remaining else None
        
        return winner, round_num, len(self.data[key]['done_list']), len(participants), next_up

# 全局实例
lottery = DormLotterySystem()

def load_users():
    """从users.json加载用户配置"""
    users_file = 'users.json'
    if os.path.exists(users_file):
        try:
            with open(users_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    # 默认用户(fallback)
    return {
        'User1': {'avatar': 'https://via.placeholder.com/150'},
        'User2': {'avatar': 'https://via.placeholder.com/150'},
        'User3': {'avatar': 'https://via.placeholder.com/150'},
        'User4': {'avatar': 'https://via.placeholder.com/150'}
    }

def get_users():
    """每次请求时重新加载，支持热更新"""
    return load_users()

# ========== 路由 ==========

@app.route('/')
def dashboard():
    """首页: 显示所有队列"""
    queues = lottery.get_all_queues()
    return render_template('dashboard.html', queues=queues, users=get_users())

@app.route('/select', methods=['GET', 'POST'])
def select_participants():
    """页面1: 选择参与者"""
    if request.method == 'POST':
        selected = request.form.getlist('participants')
        if len(selected) >= 2:
            session['participants'] = selected
            return redirect(url_for('queue_status'))
    
    return render_template('select.html', users=get_users())

@app.route('/status')
def queue_status():
    """页面2: 显示队列状态"""
    # 优先从URL参数获取，否则从session获取
    participants_param = request.args.get('participants')
    if participants_param:
        participants = participants_param.split(',')
        session['participants'] = participants
    else:
        participants = session.get('participants', [])
    if not participants:
        return redirect(url_for('select_participants'))
    
    candidates, done_list, round_num = lottery.check_status(participants)
    
    return render_template('status.html',
                           participants=participants,
                           candidates=candidates,
                           done_list=done_list,
                           round_num=round_num,
                           users=get_users())

@app.route('/draw', methods=['POST'])
def draw_winner():
    """随机抽签"""
    participants = session.get('participants', [])
    if not participants:
        return redirect(url_for('select_participants'))
    
    winner, round_num, completed, total, next_up = lottery.pick_winner(participants)
    session['last_winner'] = winner
    session['last_round'] = round_num
    session['completed'] = completed
    session['total'] = total
    session['next_up'] = next_up
    
    return redirect(url_for('show_winner'))

@app.route('/manual_pick/<name>', methods=['POST'])
def manual_pick(name):
    """手动指定某人"""
    participants = session.get('participants', [])
    if not participants:
        return redirect(url_for('select_participants'))
    
    candidates, done_list, round_num = lottery.check_status(participants)
    
    # 验证这个人是候选人
    if name not in candidates:
        return redirect(url_for('queue_status'))
    
    # 手动添加到done_list
    key = lottery.get_queue_key(participants)
    lottery.data[key]['done_list'].append(name)
    lottery._save_data()
    
    # 计算进度
    completed = len(lottery.data[key]['done_list'])
    total = len(participants)
    remaining = [c for c in candidates if c != name]
    next_up = remaining[0] if remaining else None
    
    session['last_winner'] = name
    session['last_round'] = round_num
    session['completed'] = completed
    session['total'] = total
    session['next_up'] = next_up
    
    return redirect(url_for('show_winner'))

@app.route('/winner')
def show_winner():
    """页面3: 显示中签者"""
    winner = session.get('last_winner')
    if not winner:
        return redirect(url_for('select_participants'))
    
    return render_template('winner.html',
                           winner=winner,
                           round_num=session.get('last_round', 1),
                           completed=session.get('completed', 0),
                           total=session.get('total', 0),
                           next_up=session.get('next_up'),
                           users=get_users())

@app.route('/confirm', methods=['POST'])
def confirm_mission():
    """确认完成，返回首页"""
    return redirect(url_for('dashboard'))

@app.route('/clear_all', methods=['POST'])
def clear_all_history():
    """清除所有历史记录"""
    lottery.data = {}
    lottery._save_data()
    session.clear()
    return redirect(url_for('dashboard'))

@app.route('/delete_queue/<path:queue_key>', methods=['POST'])
def delete_queue(queue_key):
    """删除单个队列"""
    if queue_key in lottery.data:
        del lottery.data[queue_key]
        lottery._save_data()
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
