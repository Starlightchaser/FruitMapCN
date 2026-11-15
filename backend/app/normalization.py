"""Explicit-name classification and conservative splitting of supplied regions.

No network lookup, cultivar inference, or missing administrative parent inference.
"""
import re


UNKNOWN_PRODUCTS = {'水果', '果蔬', '瓜果'}
CATEGORY_GROUPS = {
    '仁果类': ['苹果','梨','山楂','枇杷'],
    '核果类': ['桃','樱桃','李','杏','梅','枣'],
    '浆果及其他小型水果': ['猕猴桃','蓝莓','黑莓','覆盆子','草莓','桑葚','葡萄'],
    '柑橘类': ['柑橘'],
    '瓜果类': ['西瓜','甜瓜'],
    '热带、亚热带及其他鲜果': ['杨梅','无花果','橄榄','余甘子','牛油果','石榴','芒果','荔枝','龙眼','菠萝','香蕉','火龙果','百香果','柿','人参果'],
}


def classify_product(name: str, old_category: str) -> tuple[str, bool]:
    # Specific whole names must precede single-character suffixes, especially 桃/梨/柑.
    for token, category in (
        ('猕猴桃','猕猴桃'),('樱桃','樱桃'),('桃形李','李'),
        ('余甘子','余甘子'),('油柑','余甘子'),('油甘','余甘子'),
        ('橄榄','橄榄'),('青梅','梅'),('覆盆子','覆盆子'),('黑莓','黑莓'),
        ('蓝莓','蓝莓'),('草莓','草莓'),('西甜瓜','瓜类（待细分）'),
        ('西香瓜','瓜类（待细分）'),('西瓜','西瓜'),('哈密瓜','甜瓜'),
        ('白梨瓜','甜瓜'),('香瓜','甜瓜'),('甜瓜','甜瓜'),
    ):
        if token in name:
            return category, '待细分' not in category
    if name in UNKNOWN_PRODUCTS:
        return '待细分', False
    if old_category in ('柑橘','柑橘类'):
        return '柑橘', True
    allowed={c for items in CATEGORY_GROUPS.values() for c in items}
    return old_category, old_category in allowed


def province_aliases(names: list[str]) -> dict[str,str]:
    aliases={name:name for name in names}
    for name in names:
        alias=re.sub(r'(?:壮族自治区|回族自治区|维吾尔自治区|自治区|特别行政区|省|市)$','',name)
        aliases[alias]=name
    return aliases


def build_vocabulary(rows: list[dict]) -> tuple[set[str],set[str]]:
    """Known written forms disambiguate 市; never supply an absent parent."""
    cities={'三亚市','无锡市','普洱市'}
    counties={'资兴市','库尔勒市','蒙自市','会理市','庄河市','余姚市','昆玉市','孟连傣族拉祜族佤族自治县'}
    for row in rows:
        origin=row['full_origin']
        for match in re.finditer(r'(?:省|自治区)([^县区旗]+?市)([^县区旗]+?市)',origin):
            cities.add(match[1]);counties.add(match[2])
        city=row['city']
        if city.endswith(('市','州','地区','盟')) and city.count('市')<=1:
            cities.add(city)
        county=row['county']
        for item in re.split(r'[/、]',county):
            item=item.strip()
            first=re.match(r'.+?(?:县区|自治县|自治旗|县|区|旗)',item)
            if first and first[0]==item and not any(s in item for s in ('省','市','镇','乡','村','街道','社区','办事处')) and not re.search(r'州.+(?:县|区|旗)$',item):
                counties.add(item)
    counties-=cities
    return cities,counties


def _aliases(names: set[str]) -> dict[str,str]:
    result={}
    for name in sorted(names,key=lambda x:(-len(x),x)):
        result.setdefault(name,name)
        short=re.sub(r'(?:自治州|州|地区|盟|自治县|自治旗|县|区|旗|市)$','',name)
        result.setdefault(short,name)
        ethnic=re.split(r'土家族|苗族|哈尼族|彝族|傣族|拉祜族|佤族|回族|蒙古族|藏族|布依族|满族|壮族|维吾尔族|朝鲜族|哈萨克族',short)[0]
        if len(ethnic)>=2:
            result.setdefault(ethnic,name)
            if name.endswith('自治州'):
                result.setdefault(ethnic+'州',name)
    return result


def split_regions(row: dict, province_names: list[str], vocabulary: tuple[set[str],set[str]]) -> list[dict]:
    aliases=province_aliases(province_names)
    cities,counties=vocabulary
    city_alias,county_alias=_aliases(cities),_aliases(counties)
    county_alias['孟连']=county_alias['孟连县']='孟连傣族拉祜族佤族自治县'
    # The full original scope is authoritative for splitting; extra province text is also retained.
    origin=row['full_origin']
    tokens=[s.strip() for s in re.split(r'[、，,/；;]',origin) if s.strip()]
    if not tokens:
        tokens=[row['province']]
    results=[]; inherited=''
    for token in tokens:
        found=next((a for a in sorted(aliases,key=len,reverse=True) if token.startswith(a)),None)
        if found:
            province=aliases[found];rest=token[len(found):];inherited=province
        else:
            # "浙江慈溪、余姚" explicitly shares the preceding province.
            province=inherited or aliases.get(row['province'],'')
            rest=token
        rest=rest.removesuffix('等').strip()
        city=county=town=''
        special_context=''
        if rest.startswith('杨凌示范区'):
            rest=rest.removeprefix('杨凌示范区')
            special_context='杨凌示范区（来源中的功能区范围）'
        corps=re.match(r'生产建设兵团第.+?师(昆玉市)(.*)',rest)
        if corps:
            results.append(dict(province=province,city='',county=corps[1],township_village=corps[2],split_scope=token,unplaced_detail='兵团师级信息见产地原文'))
            continue
        def take(mapping):
            nonlocal rest
            match=next((a for a in sorted(mapping,key=len,reverse=True) if a and rest.startswith(a)),None)
            if match:
                rest=rest[len(match):]
                return mapping[match]
            return ''
        # Single county-level 市 names take precedence when their role was explicit elsewhere.
        county=take(county_alias)
        if not county:
            spelled_city=re.match(r'^([^县区旗]+?市)',rest)
            if spelled_city:
                city=spelled_city[1];rest=rest[spelled_city.end():]
            else:
                city=take(city_alias)
            if not city:
                m=re.match(r'^([^县区旗镇乡村]*?(?:自治州|州|地区|盟|市))',rest)
                if m:
                    city=m[1];rest=rest[m.end():]
            county=take(county_alias)
            if not county:
                m=re.match(r'^(.+?(?:县区|自治县|自治旗|县|区|旗|市))',rest)
                if m and not re.search(r'镇|乡|村|街道',m[1]):
                    county=m[1];rest=rest[m.end():]
        if rest=='阳山' and city=='无锡市':
            town='阳山镇';rest=''
        if re.search(r'街道|街$|镇|乡|村|社区|苏木|团|兵团|师|农场',rest):
            town=rest
            rest=''
        # Province itself can contain information missing from the old full-origin field.
        if len(tokens)==1 and row['province'] not in aliases and row['province'] not in origin:
            extra=row['province']
            if extra and extra not in token:
                rest='；'.join(filter(None,(rest,'原省份附带范围：'+extra)))
        results.append(dict(province=province,city=city,county=county,township_village=town,
                            split_scope=token,unplaced_detail='；'.join(filter(None,(rest,special_context)))))
    # Equal explicit scopes need only one new row.
    return list({(r['province'],r['city'],r['county'],r['township_village'],r['split_scope']):r for r in results}.values())
