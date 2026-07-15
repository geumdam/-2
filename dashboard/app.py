# -*- coding: utf-8 -*-
# 미니 프로젝트 2: 카카오T vs 우버택시 리뷰 비교 대시보드
# 이름: 송금담
import json
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title='카카오T vs 우버택시', page_icon='🚕', layout='wide')

BASE = Path(__file__).parent
DATA_PATH = BASE / 'data.json'
REVIEWS_PATH = BASE / 'reviews_mini.csv'

if not DATA_PATH.exists():
    st.error('data.json 파일이 없습니다. 노트북의 내보내기 셀을 먼저 실행해 주세요.')
    st.stop()

with open(DATA_PATH, encoding='utf-8') as f:
    data = json.load(f)


@st.cache_data
def load_reviews():
    if not REVIEWS_PATH.exists():
        return None
    df = pd.read_csv(REVIEWS_PATH)
    df['작성일'] = pd.to_datetime(df['작성일'], errors='coerce')
    return df.dropna(subset=['작성일'])


reviews = load_reviews()
KAKAO_COLOR, UBER_COLOR = '#FEE500', '#555555'
s = data['summary']

# ---------- 헤더 ----------
st.title('🚕 카카오T vs 우버택시')
st.caption('리뷰 72,000건이 알려주는 상황별 택시 앱 선택 가이드 · 데이터 수집일 2026-07-15')

c1, c2, c3, c4 = st.columns(4)
c1.metric('카카오T 리뷰 수', f"{s['kakao_total']:,}건")
c2.metric('우버택시 리뷰 수', f"{s['uber_total']:,}건")
c3.metric('카카오T 평균 평점', f"{s['kakao_mean']}점")
c4.metric('우버택시 평균 평점', f"{s['uber_mean']}점")

st.divider()

# ---------- 탭 ----------
tab1, tab6, tab2, tab3, tab4, tab5 = st.tabs(
    ['📊 평점 분포', '⏰ 시간 패턴', '🔍 불만 분석', '📰 뉴스 교차 검증', '✅ 결론: 뭘 탈까?', '🔎 리뷰 직접 검색'])

with tab1:
    st.subheader('평점 분포 비교 (구글 플레이, 비율 %)')
    st.caption('두 앱의 리뷰 수가 4배 이상 차이 나므로 개수가 아닌 비율로 비교했습니다.')
    rd = pd.DataFrame(data['rating_dist']).set_index('평점')
    st.bar_chart(rd, color=[KAKAO_COLOR, UBER_COLOR], stack=False)
    st.info('두 앱 모두 5점과 1점에 몰린 양극화 분포입니다 (카카오T: 1점 35%·5점 50%, 우버: 1점 41%·5점 46%). '
            '리뷰는 아주 만족했거나 아주 불만족한 사용자가 주로 남긴다는 점을 감안하고 봐야 합니다.')

    if reviews is not None:
        st.subheader('월별 평균 평점 추이')
        monthly = (reviews.set_index('작성일')
                   .groupby('플랫폼')['평점']
                   .resample('ME').mean().round(2)
                   .reset_index()
                   .pivot(index='작성일', columns='플랫폼', values='평점'))
        recent = monthly.tail(36)  # 최근 3년
        st.line_chart(recent, color=[KAKAO_COLOR, UBER_COLOR])
        st.caption('최근 3년, 월 단위 평균. 특정 시점의 급락은 업데이트 이슈나 요금 개편 등과 겹치는 경우가 많습니다.')

with tab6:
    st.subheader('리뷰가 몰리는 시간대는 언제일까?')
    if reviews is None:
        st.warning('reviews_mini.csv 파일이 필요합니다.')
    else:
        st.caption('⚠️ 탑승 시각이 아니라 리뷰 "작성" 시각 기준입니다. 다만 불만 리뷰는 이용 직후에 '
                   '작성되는 경향이 있어 이용 패턴의 간접 지표로 볼 수 있습니다.')
        only_bad = st.checkbox('😡 불만 리뷰(1~2점)만 보기', value=False)
        src = reviews[reviews['평점'] <= 2] if only_bad else reviews

        colA, colB = st.columns(2)
        with colA:
            st.markdown('#### 시간대별 분포 (%)')
            counts = (src.assign(시간대=src['작성일'].dt.hour)
                      .groupby(['시간대', '플랫폼']).size().unstack('플랫폼'))
            hourly = (counts / counts.sum() * 100).round(2)   # 플랫폼별 합계 100%로 정규화
            st.bar_chart(hourly, color=[KAKAO_COLOR, UBER_COLOR], stack=False)
        with colB:
            st.markdown('#### 요일별 분포 (%)')
            day_names = ['월', '화', '수', '목', '금', '토', '일']
            counts = (src.assign(요일=src['작성일'].dt.dayofweek)
                      .groupby(['요일', '플랫폼']).size().unstack('플랫폼'))
            daily = (counts / counts.sum() * 100).round(2)
            daily.index = [f'{i + 1}.{day_names[i]}' for i in daily.index]  # 1.월 ~ 7.일 (정렬 순서 고정)
            st.bar_chart(daily, color=[KAKAO_COLOR, UBER_COLOR], stack=False)

        peak_hour = hourly.mean(axis=1).idxmax()
        st.info(f'리뷰 작성이 가장 몰리는 시간대는 **{peak_hour}시** 전후입니다. '
                '위 체크박스로 불만 리뷰만 걸러 보면, 어느 시간대의 경험이 특히 나빴는지 비교할 수 있습니다.')

with tab2:
    st.subheader('불만 리뷰(1~2점) 카테고리별 언급률')
    st.caption('단위: 불만 리뷰 100건당 언급 수 (리뷰 수 차이를 정규화)')
    cat = pd.DataFrame(data['category']).set_index('카테고리')
    st.bar_chart(cat, color=[KAKAO_COLOR, UBER_COLOR], horizontal=True, stack=False)

    colA, colB = st.columns(2)
    with colA:
        st.markdown('#### 🟡 카카오T 불만 키워드 TOP 10')
        st.dataframe(pd.DataFrame(data['keywords']['카카오T'], columns=['키워드', '빈도']),
                     hide_index=True, use_container_width=True)
    with colB:
        st.markdown('#### ⚫ 우버택시 불만 키워드 TOP 10')
        st.dataframe(pd.DataFrame(data['keywords']['우버택시'], columns=['키워드', '빈도']),
                     hide_index=True, use_container_width=True)

    st.markdown('#### 핵심 발견')
    st.markdown(
        '- **요금 자체 불만은 사실상 동률** (8.4 vs 8.7) — "우버는 비싸다"는 통념과 다름\n'
        '- **우버의 약점 = 결제 시스템** (53.9 vs 18.7, 약 3배) — 카드 등록 장벽\n'
        '- **카카오T의 약점 = 경로/위치** (33.7 vs 18.6, 약 2배) — 픽업 위치 오류\n'
        '- **기사 서비스 불만은 양쪽 공통 1위** — 업계 공통 과제'
    )
    st.markdown('궁금한 키워드가 있다면 → **🔎 리뷰 직접 검색** 탭에서 실제 리뷰를 확인해보세요.')

with tab3:
    st.subheader('뉴스 데이터 교차 검증 (2026.1 ~ 2026.7)')
    st.caption('네이버 뉴스를 requests + BeautifulSoup으로 수집, 3단계 정제(전체 수집 → 기간 필터 → 정밀 필터)')
    colA, colB = st.columns(2)
    with colA:
        st.metric('카카오T 택시 할인/이벤트 보도', '0건')
        st.markdown('검색된 기사는 카카오뱅크·카카오페이 등 **계열사 기사**뿐, '
                    '카카오T 택시 할인 기사는 찾지 못했습니다.')
    with colB:
        st.metric('우버택시 할인/이벤트 보도', '다수')
        st.markdown(
            '- 우버 택시 **최대 50% 할인**, 한국 첫 멤버 데이\n'
            '- **공항행 택시 100원** 프로모션\n'
            '- 설 연휴 국내외 여행객 할인 프로모션\n'
            '- 네이버 멤버십 이동 혜택 제휴'
        )
    st.success('불만 리뷰 속 할인 언급률 19배 차이(20.4 vs 1.1)와 뉴스 보도가 같은 방향을 가리킵니다. '
               '서로 독립적인 두 데이터가 모두 **"요금 혜택은 우버 우위"**를 지지합니다.')

with tab4:
    st.subheader('그래서 부산대 갈 때 뭘 타야 하나?')
    colA, colB, colC = st.columns(3)
    with colA:
        st.markdown('### 🟡 카카오T')
        st.markdown('**처음 이용 / 지금 당장 급할 때**')
        st.markdown('우버는 결제 시스템 불만이 카카오의 약 3배. '
                    '첫 이용 시 카드 등록에서 막힐 위험이 크므로, 급할 땐 카카오T가 무난합니다.')
    with colB:
        st.markdown('### ⚫ 우버택시')
        st.markdown('**자주 이용 / 교통비 절약**')
        st.markdown('요금 불만은 카카오와 동률인데 할인 이벤트는 압도적으로 활발. '
                    '카드 등록만 미리 해두면 경제적입니다.')
    with colC:
        st.markdown('### 📍 위치가 복잡한 곳')
        st.markdown('**우버택시 우세**')
        st.markdown('카카오T는 픽업 위치/경로 불만이 우버의 약 2배. '
                    '복잡한 캠퍼스나 골목에서는 참고하세요.')
    st.divider()
    st.markdown('#### 💡 데이터가 말하는 개선 제안')
    with st.expander('🟡 카카오T가 개선해야 할 것 — 픽업 위치 정확도'):
        st.markdown(
            '- 경로/위치 불만 언급률이 우버의 약 2배 (33.7 vs 18.6)\n'
            '- 실제 리뷰: *"지도를 움직여 탑승 위치를 정하라매요, 왜 지맘대로…"*, '
            '*"택시가 이미 근처까지 왔는데 눈 앞에 보이지 않음"*\n'
            '- **제안**: 지도에서 픽업 지점 지정 UX 개선, GPS 보정 강화. '
            '"위치" 불만은 앱이 통제할 수 있는 영역이라 개선 효과가 즉각적일 것')
    with st.expander('⚫ 우버택시가 개선해야 할 것 — 카드 등록 진입장벽'):
        st.markdown(
            '- 결제 시스템 불만 언급률이 카카오의 약 3배 (53.9 vs 18.7)\n'
            '- 실제 리뷰: *"온갖 카드를 등록해도 다 사용안됨"*, '
            '*"입력한 정보 틀린거 하나 없는데 등록이 안 됨"*\n'
            '- **제안**: 국내 카드사 호환성 개선, 등록 실패 시 원인 안내 강화, 간편결제(카카오페이·네이버페이) 연동. '
            '할인 마케팅으로 데려온 신규 사용자가 결제 단계에서 이탈하는 구조가 가장 아까운 지점')
    st.markdown('**공통 과제**: 어느 앱을 쓰든 불만 1위는 "기사"였습니다. '
                '앱은 달라도 결국 타는 택시는 같기 때문입니다.')
    st.caption('데이터: 구글 플레이 리뷰(한국어 전체) + 앱스토어 리뷰(최신 500건) + 네이버 뉴스 · '
               '분석: KoNLPy(Okt) 형태소 분석, 카테고리별 언급률 정규화')

with tab5:
    st.subheader('리뷰 직접 검색해보기')
    if reviews is None:
        st.warning('reviews_mini.csv 파일이 없습니다. 노트북의 리뷰 내보내기 셀을 실행한 뒤 '
                   'dashboard 폴더에 복사해 주세요.')
    else:
        st.caption(f'전체 {len(reviews):,}건의 실제 리뷰에서 궁금한 키워드를 검색해보세요. '
                   '(예: 카드, 위치, 할인, 취소, 기사님)')

        f1, f2, f3 = st.columns([2, 1, 1])
        with f1:
            keyword = st.text_input('🔎 검색어', placeholder='예: 카드 등록')
        with f2:
            platforms = st.multiselect('플랫폼', ['카카오T', '우버택시'],
                                       default=['카카오T', '우버택시'])
        with f3:
            score_range = st.slider('평점 범위', 1, 5, (1, 5))

        result = reviews[reviews['플랫폼'].isin(platforms)]
        result = result[result['평점'].between(score_range[0], score_range[1])]
        if keyword.strip():
            for word in keyword.split():
                result = result[result['리뷰내용'].str.contains(word, na=False)]

        colA, colB = st.columns(2)
        for name, col in [('카카오T', colA), ('우버택시', colB)]:
            part = result[result['플랫폼'] == name]
            if name in platforms:
                col.metric(f'{name} 검색 결과', f'{len(part):,}건',
                           f'평균 {part["평점"].mean():.2f}점' if len(part) else None,
                           delta_color='off')

        st.dataframe(
            result.sort_values('작성일', ascending=False)
                  .head(300)
                  .assign(작성일=lambda d: d['작성일'].dt.strftime('%Y-%m-%d')),
            hide_index=True, use_container_width=True, height=420,
            column_config={'리뷰내용': st.column_config.TextColumn(width='large')},
        )
        if len(result) > 300:
            st.caption(f'최신순 300건만 표시 중 (전체 {len(result):,}건)')
