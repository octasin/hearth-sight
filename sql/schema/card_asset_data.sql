-- mirror: 对账基准，勿直接执行

-- dynamic-columns: 管线动态增列，库中多出的列视为合法漂移

-- 分区父表：子表 *_vNNN 不入镜像

-- 语义见 docs/specs/schema/pg/card_asset_data.md（为什么/读写方）

CREATE TABLE card_asset_data (
    version_id                      integer NOT NULL,
    m_id                            integer NOT NULL,
    m_name                          locale_text,
    m_shortname                     locale_text,
    m_artistname                    text,
    m_flavortext                    locale_text,
    m_textinhand                    locale_text,
    m_howtogetcard                  locale_text,
    m_noteminiguid                  text,
    m_changeversion                 integer,
    m_craftingevent                 text,
    m_gameplayevent                 text,
    m_creditscardname               text,
    m_targetarrowtext               locale_text,
    m_howtogetgoldcard              locale_text,
    m_suggestionweight              integer,
    m_featuredcardsevent            text,
    m_cardtextbuildertype           integer,
    m_goldencraftingevent           text,
    m_howtogetdiamondcard           locale_text,
    m_signatureartistname           text,
    m_diamondcraftingevent          text,
    m_howtogetsignaturecard         locale_text,
    m_signaturecraftingevent        text,
    m_battlegroundsactiveevent      text,
    m_watermarktextureoverride      text,
    m_battlegroundseverygameevent   text,
    m_battlegroundsearlyaccessevent text,
    PRIMARY KEY (version_id, m_id)
);
