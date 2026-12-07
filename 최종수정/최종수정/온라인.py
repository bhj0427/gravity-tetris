import json
import threading
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from 이펙트 import get_korean_font


class OnlineRoom:
    def __init__(self, url, code):
        self.url = url.rstrip('/') + '/room'
        self.code = code
        self.state = dict(board=[0]*200, stage=1, score=0, over=False)
        self.peer = None
        self.status = '서버에 연결 중...'
        self.ready = False
        self.closed = threading.Event()
        threading.Thread(target=self.run, daemon=True).start()

    def request(self, **data):
        req = Request(self.url, json.dumps(data).encode(), {'Content-Type': 'application/json'})
        try:
            with urlopen(req, timeout=3) as res:
                return json.loads(res.read())
        except HTTPError as e:
            err_msg = json.loads(e.read()).get('error', '서버 오류')
            err_map = {
                'Server full': '서버 인원이 가득 찼습니다.',
                'Room not found': '해당 방 코드를 찾을 수 없습니다.',
                'Room full': '방 인원이 가득 찼습니다.',
                'Unknown action': '잘못된 요청입니다.',
                'Invalid session or board': '세션 또는 보드 데이터가 올바르지 않습니다.',
            }
            raise ValueError(err_map.get(err_msg, err_msg)) from e

    def run(self):
        try:
            result = self.request(action='join' if self.code else 'create', code=self.code)
            self.code, token = result['code'], result['token']
        except Exception as e:
            self.status = str(e)[:70]
            return
        while not self.closed.is_set():
            try:
                response = self.request(action='sync', code=self.code, token=token, state=self.state)
                self.peer = response['peer']
                self.ready |= self.peer is not None
                self.status = '상대방 연결 완료' if self.peer else ('상대방 연결이 끊어졌습니다' if self.ready else '상대방 입장을 기다리는 중...')
            except Exception:
                self.peer = None
                self.status = '연결 끊김 - 재연결 시도 중...'
            self.closed.wait(.16)

    def update(self, game):
        def shade(color):
            if not color:
                return 0
            r, g, b = color[:3]
            return max(1, (r & 224) | ((g & 224) >> 3) | (b >> 6))
        board = [shade(c) for row in game.grid for c in row]
        if not game.game_over:
            for dy, row in enumerate(game.shape):
                for dx, cell in enumerate(row):
                    x, y = game.current_x+dx, game.current_y+dy
                    if cell and 0 <= x < 10 and 0 <= y < 20:
                        board[y*10+x] = shade(game.color)
        self.state = dict(board=board, stage=game.stage, score=game.score, over=game.game_over)

    def draw(self, pygame, surface, x, game):
        pygame.draw.rect(surface, (12, 18, 34), (x, 0, 520, 600))
        font = get_korean_font(18, bold=True)
        small = get_korean_font(14, bold=False)

        def text(value, y, f=font):
            surface.blit(f.render(value, True, (218, 233, 255)), (x + 26, y))

        text('온라인 점수 대결', 24)
        text(f'방 코드: {self.code or "--------"}', 54)
        text(self.status, 83, small)
        peer = self.peer
        if not peer:
            return
        text(f"상대방  |  스테이지 {peer['stage']}  |  {peer['score']:,} 점", 112)
        for i, c in enumerate(peer['board']):
            color = ((c >> 5) * 36, ((c >> 2) & 7) * 36, (c & 3) * 85) if c else (24, 35, 54)
            pygame.draw.rect(surface, color, (x + 26 + i % 10 * 18, 149 + i // 10 * 18, 17, 17))
        if game.game_over and peer['over']:
            result_txt = '무승부' if game.score == peer['score'] else ('승리!' if game.score > peer['score'] else '패배...')
            text(result_txt, 531)
        elif peer['over']:
            text('상대방 게임 오버', 531)
