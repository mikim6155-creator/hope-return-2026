import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import datetime

# 페이지 설정
st.set_page_config(page_title="2026 희망리턴패키지 교육신청", layout="wide")

# CSS: 마스터 가이드라인 (필수교육 검정 강조 및 디자인 고정)
st.markdown("""
    <style>
    .stCheckbox [data-testid="stWidgetLabel"] p:has(span:contains("필수")) {
        color: #000000 !important; font-weight: 900 !important; font-size: 16px !important;
    }
    .stCheckbox [data-testid="stWidgetLabel"] p { color: #333333 !important; font-weight: 400 !important; }
    .stCheckbox { border-bottom: 1px dashed #ddd; padding: 4px 0; }
    .big-category { background-color: #2c3e50; color: white; padding: 10px; border-radius: 5px; margin-top: 25px; }
    .sub-category { background-color: #f8f9fa; padding: 6px; border-left: 5px solid #2c3e50; margin-top: 12px; font-weight: bold; }
    </style>
    """, unsafe_allow_html=True)

# [연동 로직] 구글 시트 연결
try:
    conn = st.connection("gsheets", type=GSheetsConnection)
except:
    st.error("⚠️ 구글 시트 연결 설정(Secrets)을 확인해주세요.")

# --- 1. 세션 상태 관리 (에러 방지를 위한 초기화) ---
if 'common_dict' not in st.session_state: st.session_state.common_dict = {}
if 'special_dict' not in st.session_state: st.session_state.special_dict = {}
if 'active_spec_cat' not in st.session_state: st.session_state.active_spec_cat = None
if 'submitted' not in st.session_state: st.session_state.submitted = False

# 실시간 시간 계산 (필수 3.5H 기본 포함)
common_hours = round(sum(st.session_state.common_dict.values()), 1)
special_hours = round(sum(st.session_state.special_dict.values()), 1)
total_hours = round(3.5 + common_hours + special_hours, 1)

st.title("2026년도 희망리턴패키지 실전교육이수 커리큘럼 (부울경)")

# --- 2. 사이드바 (실시간 합계창) ---
with st.sidebar:
    st.header("📋 신청자 정보 입력")
    u_name = st.text_input("이름", placeholder="성함 입력")
    c_name = st.text_input("업체명", placeholder="상호명 입력")
    u_cat = st.selectbox("구분", ["경영개선", "재창업"])
    u_phone = st.text_input("전화번호", placeholder="010-0000-0000")
    
    st.divider()
    st.write(f"### 🕒 총 합계: **{total_hours} / 17.0H**")
    st.progress(min(1.0, total_hours / 17.0))
    st.write(f"- 필수교육: 3.5H (고정)")
    st.write(f"- 업종공통: {common_hours} / 6.5H {'✅' if common_hours >= 6.5 else ''}")
    st.write(f"- 업종특화: {special_hours} / 7.0H {'✅' if special_hours >= 7.0 else ''}")
    
    if total_hours >= 17.0:
        st.success("🎯 17시간 충족! 제출 가능")
        if st.button("최종 신청서 제출", use_container_width=True):
            if not u_name or not c_name or not u_phone:
                st.error("신청자 정보를 모두 입력해주세요.")
            else:
                # 데이터 취합
                sel_list = ["필수 4종"] + list(st.session_state.common_dict.keys()) + list(st.session_state.special_dict.keys())
                new_row = pd.DataFrame([{
                    "이름": u_name, "업체명": c_name, "구분": u_cat, "전화번호": u_phone,
                    "선택강좌": ", ".join(sel_list), "총시간": f"{total_hours}H",
                    "신청일시": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }])
                try:
                    df = conn.read(worksheet="Sheet1")
                    updated_df = pd.concat([df, new_row], ignore_index=True)
                    conn.update(worksheet="Sheet1", data=updated_df)
                    st.session_state.submitted = True
                    st.rerun()
                except Exception as e:
                    st.error(f"시트 전송 실패: {e}\n(구글 시트 탭 이름이 'Sheet1'인지 확인하세요)")

# --- 3. 로직 함수 (가장 안정적인 실시간 반영 구조) ---
def draw_common(name, time):
    is_checked = name in st.session_state.common_dict
    lock = (common_hours >= 6.5 and not is_checked)
    # 체크박스 상태를 변수에 담아 변화 감지
    res = st.checkbox(f"{name} ({time}H)", value=is_checked, disabled=lock, key=f"c_{name}")
    if res != is_checked:
        if res: st.session_state.common_dict[name] = time
        else: st.session_state.common_dict.pop(name, None)
        st.rerun()

def draw_special(name, time, cat_name):
    is_checked = name in st.session_state.special_dict
    cat_lock = (st.session_state.active_spec_cat is not None and st.session_state.active_spec_cat != cat_name)
    time_lock = (special_hours >= 7.0 and not is_checked)
    
    res = st.checkbox(f"{name} ({time}H)", value=is_checked, disabled=(cat_lock or time_lock), key=f"s_{cat_name}_{name}")
    if res != is_checked:
        if res:
            st.session_state.special_dict[name] = time
            st.session_state.active_spec_cat = cat_name
        else:
            st.session_state.special_dict.pop(name, None)
            # 해당 업종에 남은 체크가 없으면 락 해제
            cat_keys = [f"s_{cat_name}_{n}" for n in spec_data[cat_name]] # 간략화된 키 체크
            if not any(name in st.session_state.special_dict for name, t in spec_data[cat_name]):
                st.session_state.active_spec_cat = None
        st.rerun()

# --- 4. 교육 데이터 (연구원님 원문 100% 보존) ---
common_data = {
    "AI 활용": [
        ("소담소담 토크콘서트 - 조용민 대표의 ‘AI와 소상공인의 미래’", 0.5),
        ("소상공인을 위한 생성형 AI 활용 과정(1) - 생성형 AI 시장의 인사이트와 기초 이해", 0.5),
        ("소상공인을 위한 생성형 AI 활용 과정(2) - 생성형 AI의 핵심 작동 원리", 1.0),
        ("소상공인을 위한 생성형 AI 활용 과정(3) - 시장 동향과 경쟁 구도 및 기업 적용 사례", 0.5),
        ("소상공인을 위한 생성형 AI 활용 과정(4) - 주요 생성형 AI 도구 비교와 실습", 0.5),
        ("소상공인을 위한 생성형 AI 활용 과정(5) - 프롬프트 엔지니어링 기초", 0.5),
        ("소상공인을 위한 생성형 AI 활용 과정(6) - AI 실습 - Perplexity, Copilot, Genspark 활용", 1.0),
        ("AI로 온라인 쇼핑몰 브랜드 스토리와 메인 비주얼 기획하기", 0.5),
        ("AI로 프로모션 문구·배너 아이디어 기획하기", 0.5),
        ("다양한 AI 서비스 활용 기초 - 클로드/제미나이 이해 및 활용", 0.5),
        ("고마와 지팀장! 챗지피티를 활용하기", 1.0)
    ],
    "노무&세무&법": [
        ("소상공인 노무관리 필수 상식(1) - 근로기준법, 근로계약서, 근로시간", 1.0), ("소상공인 노무관리 필수 상식(2) - 임금, 해고, 퇴직금", 0.5),
        ("홍보 좀 하려다가 위약금 물게 생겼습니다 - 온라인 광고대행 사기", 0.5), ("상가 임대차 계약 시 꼭 알아야 할 보증금 분쟁 포인트", 0.5),
        ("음악·어문·사진·미술저작물 등 외부 소스를 영상 내 활용 시 저작권", 0.5), ("사업운영 시 절세하는 꿀팁", 0.5),
        ("소규모 사업장도 꼭 지켜야하는 중대재해처벌법", 0.5), ("보이스피싱 피해사례 및 예방법(금융감독원)", 1.0),
        ("전자상거래법 시행령 및 시행규칙 개정", 0.5), ("사업자가 알아야 할 2025년 개정세법", 0.5)
    ],
    "마케팅": [
        ("[2026년]소상공인 마케팅&브랜딩 교육", 1.5), ("SNS 숏폼 콘텐츠 제작", 1.0),
        ("챗GPT로 쉽게 시장조사, 리뷰분석 하는 법", 0.5), ("텍스트 한 줄로 쉽게 시작하는 쓰레드 마케팅", 1.0),
        ("마케팅 직군의 AI 리터러시 향상하기 - 시장 분석을 위한 AI 리서치", 0.5),
        ("마케팅 직군의 AI 리터러시 향상하기 - 마케팅 블로그 포스트 생성하기", 0.5),
        ("마케팅 직군의 AI 리터러시 향상하기 - 제품 홍보 영상 편집 및 음악 생성", 0.5),
        ("고객 트렌드의 이해와 분석 방법", 0.5), ("국내 플랫폼 - 스마트스토어 활용하기", 1.5)
    ],
    "재창업": [
        ("[2026년]소상공인을 위한 비즈니스 모델 전략 수립 교육", 2.0),
        ("[2026년]소상공인 창업 트렌드", 2.0), ("고객 경험을 높이는 품질관리와 서비스 표준화", 0.5),
        ("사업자금 조달과 리스크 관리", 0.5), ("지속가능한 사업을 위한 경영위험 관리법", 0.5),
        ("전주대학교 로컬콘텐츠 중점대학 - 지식재산권 보호", 1.0), ("소상공인 365 - 데이터 기반 경영 및 창업 이해하기", 0.5),
        ("청운대학교 로컬콘텐츠 중점대학 - 2025 글로벌 스타트업 창업 특강(1)", 2.0),
        ("청운대학교 로컬콘텐츠 중점대학 - 2025 글로벌 스타트업 창업 특강(2)", 2.0),
        ("(자막포함)토크콘서트 소담소담 - 이상훈 작가의 '창업가의 습관' 강연", 1.0), ("소상공인365를 활용한 상권분석", 0.5)
    ]
}

spec_data = {
    "도소매(온오프라인)": [
        ("이커머스의 브랜드화와 자체상품 전환 전략", 1.0), ("온라인 영업 환경의 이해", 1.0), ("이커머스 사업의 종류와 플랫폼 분석", 0.5),
        ("AI로 완성하는 상세페이지 제작법", 1.0), ("쇼핑몰 유통 채널 최적화 가이드", 1.0), ("살아남는 아이템 만들기", 1.0),
        ("정부지원으로 해외 판로 개척! 수출바우처 100% 활용하기", 0.5), ("반품 불가 고지한 세일 상품 환불해달라는데 어떡하죠?", 0.5),
        ("의류 사업의 모든 것 (1)", 1.0), ("의류 사업의 모든 것 (2)", 1.0), ("재고 1도 없이 온라인 판매하는 방법! 구매대행, 무재고 창업", 1.0),
        ("성공 노하우 공유하기 - 도소매", 1.0), ("고객에게 만족을 주는 CS 매뉴얼 작성하기", 1.0), ("매장 내 상품진열법 POG 활용법", 1.0), ("효율적 원부자재 구매와 재고관리 기법", 1.0)
    ],
    "서비스업(스포츠시설운영업)": [
        ("고객이 대접받는 기분이 되는 업주의 화법", 1.0), ("고객을 사로잡는 성공 전략! 소규모 PT샵 운영 노하우", 0.5),
        ("미용실·네일샵, 학원·교습소, 헬스장 필수 법률 상식", 1.0), ("헬스장 회원권 중도 환불, 위약금은 얼마가 적당한가요?", 0.5),
        ("포털 지도 바로 알기(1) 지도 검색 시 고객이 꼭 보는 정보", 1.0), ("포털 지도 바로 알기(2) - 지도 검색 랭킹 높이는 방법", 1.0),
        ("계명대학교 로컬콘텐츠 중점대학 - 소상공인 AI 영상 마케팅(1)", 1.0), ("계명대학교 로컬콘텐츠 중점대학 - 소상공인 AI 영상 마케팅(2)", 2.0),
        ("고객을 이해하면 백전백승 - 고객데이터 관리하고 홍보하기", 0.5), ("성공 노하우 공유하기 - 서비스", 1.0), ("매장에서의 음악 저작권", 0.5), ("고객 감동 중심의 MVP 만들기", 0.5)
    ],
    "음식점업": [
        ("디테일의 차이가 매출의 차이(1) - 고객의 불편을 만족으로 만든 사례", 1.0), ("디테일의 차이가 매출의 차이(2) - 고객에게 각인되는 시그니처 서비스", 1.0),
        ("포털 지도 바로 알기(1) 지도 검색 시 고객이 꼭 보는 정보", 1.0), ("포털 지도 바로 알기(2) - 지도 검색 랭킹 높이는 방법", 1.0),
        ("(자막포함)토크콘서트 소담소담 - 김유진 대표의 외식업 장사 전략", 1.0), ("음식점, 배달음식점 식품위생관리", 0.5), ("장사 공간 운영의 기초", 1.5),
        ("배달 플랫폼 - 쿠팡이츠 활용하기", 0.5), ("배달 플랫폼 - 요기요 활용하기", 0.5), ("배달 플랫폼 - 배달의 민족 활용하기", 0.5),
        ("소상공인 상권분석의 달인 - 노하우 습득하기", 0.5), ("소상공인이 꼭 알아야 할 노무관리 비법", 0.5), ("고객이 대접받는 기분이 되는 업주의 화법", 1.0),
        ("효율적 원부자재 구매와 재고관리 기법", 1.0), ("음식점 필수! 위생등급제 취득 방법", 1.0)
    ],
    "커피/베이커리": [
        ("포털 지도 바로 알기(1) 지도 검색 시 고객이 꼭 보는 정보", 1.0), ("포털 지도 바로 알기(2) - 지도 검색 랭킹 높이는 방법", 1.0),
        ("고객이 대접받는 기분이 되는 업주의 화법", 1.0), ("사장님에게 디자인이 필요한 이유(1) 디자인 하나로 매출 올리기", 1.0),
        ("사장님에게 디자인이 필요한 이유(2) - 장사에 쓸만한 디자인 AI 활용법", 1.0), ("에스프레소 머신과 그라인더 관리 실습", 0.5),
        ("원두 관리와 에스프레소 추출 실습", 0.5), ("AI로 고객 취향 분석해 시그니처 메뉴 기획하기", 0.5), ("음식점, 배달음식점 식품위생관리", 0.5),
        ("AI로 메뉴사진에서 감성 키워드 추출해 홍보 문구 작성하기", 0.5), ("소담소담 토크콘서트 - 유정수 대표의 찾아오게 만드는 공간의 비밀", 0.5),
        ("카페 손익관리의 모든 것", 1.0), ("AI 메뉴 기획과 배달 마케팅", 0.5)
    ],
    "교육서비스업(학원,교습소)": [
        ("고객이 대접받는 기분이 되는 업주의 화법", 1.0), ("대형 어학원 이기는 ‘동네 영어학원’", 1.0), ("‘소자본’으로 동네 학원 창업 성공기", 1.0),
        ("미용실·네일샵, 학원·교습소, 헬스장 필수 법률 상식", 1.0), ("신학기 동네 소규모 학원으로 살아남는 법 (1)", 1.0), ("신학기 동네 소규모 학원으로 살아남는 법 (2)", 1.0),
        ("작은 학원으로 성공하는 생존 전략 노하우", 1.0), ("에듀테크의 미래를 이끄는 '럭스로보'", 0.5), ("1인 사업가의 퍼스널 브랜딩", 1.0),
        ("K-POP 댄스학원 마케팅 전략 & 운영 노하우", 0.5), ("김미경 스타강사와 함께하는 Cheer-up 특강", 1.0)
    ],
    "숙박업": [
        ("숙박시설 온라인 예약 플랫폼 활용 마케팅", 1.0), ("공유숙박 및 스테이 비즈니스 트렌드", 1.0), ("AI로 숙소 콘셉트·지역 특화 홍보 콘텐츠 기획하기", 0.5),
        ("AI로 고객 문의 예약 응대 자동화 시나리오 기획하기", 0.5), ("[2026년] 전국민(성인) 대상 자살예방 인식개선 교육", 1.0), ("서비스 업종 브랜딩 및 공간 구성", 1.0),
        ("고객 응대 및 CS 매뉴얼 강화", 1.0), ("디테일의 차이가 매출의 차이(1) - 고객의 불편을 만족으로 만든 사례", 1.0),
        ("디테일의 차이가 매출의 차이(2) - 고객에게 각인되는 시그니처 서비스", 1.0), ("소담소담 토크콘서트 - 유정수 대표의 찾아오게 만드는 공간의 비밀", 0.5)
    ],
    "제조업": [
        ("소상공인을 위한 스마트 팩토리 기초", 1.0), ("시제품 제작 및 크라우드 펀딩 활용법", 1.0), ("데이터로 분석하는 온라인 유통 트렌드", 1.0),
        ("고객을 사로잡는 상품 상세페이지 제작기법", 1.0), ("스마트스토어 입점 및 매출 증대 전략", 1.5), ("SNS 숏폼 콘텐츠 제작 실습", 1.0),
        ("인스타그램을 활용한 동네 가게 홍보 전략", 1.0), ("1인 사업가의 퍼스널 브랜딩 전략", 1.0), ("재창업 성공 사례 분석 및 사업화 전략", 1.0),
        ("실패를 자산으로 만드는 경영 개선 노하우", 1.0), ("소자본 창업 및 유망 아이템 선정 전략", 1.0)
    ],
    "개인서비스업(미용실,뷰티)": [
        ("뷰티 아이템의 해외판로 개척", 0.5), ("K-뷰티, 해외시장 진출 전략", 0.5), ("AI 활용 콘텐츠 제작(뷰티)", 0.5), ("성공 노하우 공유하기 - 뷰티", 0.5),
        ("고객이 대접받는 기분이 되는 업주의 화법", 1.0), ("성공 노하우 공유하기 - 서비스", 1.0), ("고객이 만족하는 클래식 커트&스타일링 실습", 1.0),
        ("뷰티샵의 트렌드와 창업", 0.5), ("열펌 시술 후 모발이 손상되었다는 고객, 어떻게 원만히 해결하죠?", 0.5),
        ("미용실·네일샵, 학원·교습소, 헬스장 필수 법률 상식", 1.0), ("미용실 개업 시 절대 잊어서는 안되는 것이 있다 / 소상공인 인터뷰", 0.5),
        ("토탈 뷰티샵 성공전략, 작게 시작해서 크게 성공하라 (1)", 1.0), ("토탈 뷰티샵 성공전략, 작게 시작해서 크게 성공하라 (2)", 1.0)
    ]
}

# --- 5. 본문 레이아웃 ---
if not st.session_state.submitted:
    # Ⅰ. 필수교육
    st.markdown("<div class='big-category'><h2>Ⅰ. 필수교육 (3.5H 고정)</h2></div>", unsafe_allow_html=True)
    m_row = st.columns(2)
    with m_row[0]:
        st.checkbox("2024년 희망리턴패키지(e나라도움 사용 매뉴얼) (0.5H) - 필수", value=True, disabled=True, key="m1")
        st.checkbox("2024년 희망리턴패키지(e나라도움 집행교육) (1.0H) - 필수", value=True, disabled=True, key="m2")
    with m_row[1]:
        st.checkbox("2024년 희망리턴패키지(사업비 편성 및 집행 유의사항) (1.0H) - 필수", value=True, disabled=True, key="m3")
        st.checkbox("[2026년] 전국민(성인) 대상 자살예방 인식개선 교육 (1.0H) - 필수", value=True, disabled=True, key="m4")

    # Ⅱ. 업종공통
    st.markdown("<div class='big-category'><h2>Ⅱ. 업종공통 (최대 6.5H 선택)</h2></div>", unsafe_allow_html=True)
    c_r1, c_r2 = st.columns(2), st.columns(2)
    with c_r1[0]:
        st.markdown("<div class='sub-category'>📍 AI 활용</div>", unsafe_allow_html=True)
        for n, t in common_data["AI 활용"]: draw_common(n, t)
    with c_r1[1]:
        st.markdown("<div class='sub-category'>📍 마케팅</div>", unsafe_allow_html=True)
        for n, t in common_data["마케팅"]: draw_common(n, t)
    with c_r2[0]:
        st.markdown("<div class='sub-category'>📍 노무&세무&법</div>", unsafe_allow_html=True)
        for n, t in common_data["노무&세무&법"]: draw_common(n, t)
    with c_r2[1]:
        st.markdown("<div class='sub-category'>📍 재창업</div>", unsafe_allow_html=True)
        for n, t in common_data["재창업"]: draw_common(n, t)

    # Ⅲ. 업종특화
    st.markdown("<div class='big-category'><h2>Ⅲ. 업종특화 (최대 7.0H / 이중 잠금)</h2></div>", unsafe_allow_html=True)
    if st.session_state.active_spec_cat: st.warning(f"🎯 현재 **[{st.session_state.active_spec_cat}]** 업종이 선택되었습니다.")
    
    s_r1, s_r2, s_r3 = st.columns(3), st.columns(3), st.columns(3)
    with s_r1[0]:
        st.markdown("<div class='sub-category'>📍 도소매(온오프라인)</div>", unsafe_allow_html=True)
        for n, t in spec_data["도소매(온오프라인)"]: draw_special(n, t, "도소매(온오프라인)")
    with s_r1[1]:
        st.markdown("<div class='sub-category'>📍 서비스업(스포츠시설운영업)</div>", unsafe_allow_html=True)
        for n, t in spec_data["서비스업(스포츠시설운영업)"]: draw_special(n, t, "서비스업(스포츠시설운영업)")
    with s_r1[2]:
        st.markdown("<div class='sub-category'>📍 음식점업</div>", unsafe_allow_html=True)
        for n, t in spec_data["음식점업"]: draw_special(n, t, "음식점업")
    with s_r2[0]:
        st.markdown("<div class='sub-category'>📍 커피/베이커리</div>", unsafe_allow_html=True)
        for n, t in spec_data["커피/베이커리"]: draw_special(n, t, "커피/베이커리")
    with s_r2[1]:
        st.markdown("<div class='sub-category'>📍 교육서비스업(학원,교습소)</div>", unsafe_allow_html=True)
        for n, t in spec_data["교육서비스업(학원,교습소)"]: draw_special(n, t, "교육서비스업(학원,교습소)")
    with s_r2[2]:
        st.markdown("<div class='sub-category'>📍 숙박업</div>", unsafe_allow_html=True)
        for n, t in spec_data["숙박업"]: draw_special(n, t, "숙박업")
    with s_r3[0]:
        st.markdown("<div class='sub-category'>📍 제조업</div>", unsafe_allow_html=True)
        for n, t in spec_data["제조업"]: draw_special(n, t, "제조업")
    with s_r3[1]:
        st.markdown("<div class='sub-category'>📍 개인서비스업(미용실,뷰티)</div>", unsafe_allow_html=True)
        for n, t in spec_data["개인서비스업(미용실,뷰티)"]: draw_special(n, t, "개인서비스업(미용실,뷰티)")

else:
    # 신청 완료 화면
    st.balloons()
    st.success(f"🎉 신청이 완료되었습니다! 데이터가 연구원님의 구글 시트로 전송되었습니다.")
    with st.container(border=True):
        st.header("📋 신청 완료 확인 (캡처 보관용)")
        st.write(f"**이름:** {u_name} | **업체명:** {c_name}")
        st.write(f"**총 시간:** {total_hours}H")
        final_list = ["필수교육 4종"] + list(st.session_state.common_dict.keys()) + list(st.session_state.special_dict.keys())
        for idx, val in enumerate(final_list, 1): st.text(f"{idx}. {val}")
    if st.button("새로 신청하기"):
        st.session_state.clear()
        st.rerun()
