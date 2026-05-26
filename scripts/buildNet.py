import os
import shutil
import json
from networkx.readwrite import json_graph

import sys
sys.path.append('D:/code/SCN')
print(sys.path)

from utils.data import preprocessor, scnmaker

raw_data_path='./data/raw/全供应链研究/上市公司' # '供应链研究/' or '全供应链研究/上市公司'
processed_data_path='./data/processed' # 供应链预处理数据和供应链图数据所在的文件夹

if __name__ == '__main__':
    # 创建文件夹
    if os.path.exists(processed_data_path+'/供应链预处理数据'):
        shutil.rmtree(processed_data_path+'/供应链预处理数据')
    os.makedirs(processed_data_path+'/供应链预处理数据')
    # 预处理数据

    SPA1, SPA0, SPAnan, SPAothers = preprocessor(raw_data_path+'供应商名称及采购额')
    CIC1, CIC0, CICnan, CICothers = preprocessor(raw_data_path+'客户名称及收入') 
    SPA1.to_csv(processed_data_path+'/供应链预处理数据/SPA1.csv',index=False, encoding='utf_8_sig')
    SPA0.to_csv(processed_data_path+'/供应链预处理数据/SPA0.csv',index=False, encoding='utf_8_sig')
    SPAnan.to_csv(processed_data_path+'/供应链预处理数据/SPAnan.csv',index=False, encoding='utf_8_sig')
    SPAothers.to_csv(processed_data_path+'/供应链预处理数据/SPAothers.csv',index=False, encoding='utf_8_sig')
    CIC1.to_csv(processed_data_path+'/供应链预处理数据/CIC1.csv',index=False, encoding='utf_8_sig')
    CIC0.to_csv(processed_data_path+'/供应链预处理数据/CIC0.csv',index=False, encoding='utf_8_sig')
    CICnan.to_csv(processed_data_path+'/供应链预处理数据/CICnan.csv',index=False, encoding='utf_8_sig')
    CICothers.to_csv(processed_data_path+'/供应链预处理数据/CICothers.csv',index=False, encoding='utf_8_sig')
    
    # 构建图数据
    years = sorted(SPA1['Year'].unique())
    print('供应链图数据的年份:', years)
    # 清空./data/供应链图数据 
    
    if os.path.exists(processed_data_path+'/供应链图数据'):
        shutil.rmtree(processed_data_path+'/供应链图数据')
    os.makedirs(processed_data_path+'/供应链图数据')

    for year in years:
        SCNet = scnmaker(raw_data_path, SPA1, CIC1, year)
        # 对于'全供应链研究'数据，将同年的数据合并成一个图，使得连续动态图简化为离散动态图
        # 若后续要做连续动态图的分析，预处理后的数据也已保留

        with open(processed_data_path+f'/供应链图数据/SCN_{year}.json', 'w', encoding='utf_8_sig') as f:
            json.dump(json_graph.node_link_data(SCNet), f)

# 还要补充一个检查是否有同年多次报告供应链的情况（或许加在scnmaker中更好）
# 并且在按照年份构造离散动态图的情况下，取当年最后一次报告的数据

# 补充一个信息补全机制：
                        # 对于供应商或客户某一方报告了供应链金额、而另一方未公布的情况，采用公布的金额作为边权
                        # 对于双方金额不一致的情况，可以选择采用供应端提供的销售额、客户端提供的采购额、最大值、最小值作为边权
                            # 具体的选择应考虑经济解释

                        # 当前选择用供应端提供的销售额作为边权：i.e. 用CIC1覆盖了SPA1中重复的边