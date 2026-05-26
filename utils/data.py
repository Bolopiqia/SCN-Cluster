import numpy as np
import pandas as pd
import networkx as nx
import os

import warnings

warnings.filterwarnings("ignore")

# ----------------------------------
#             数据预处理
# ----------------------------------
def graphloader(data_folder):
    # 导入数据
    # 读取data文件夹中的所有csv文件，并将它们合并成一个DataFrame
    
    # 如果data不包含'全供应链研究'
    if '全供应链研究' not in data_folder:
        # 获取data_folder中所有以.csv结尾的文件路径
        all_files = [os.path.join(data_folder, f) for f in os.listdir(data_folder) if f.endswith('.csv')]
        df_list = [pd.read_csv(file,skiprows=[1]) for file in all_files]
    elif '全供应链研究' in data_folder:
        # 获取data_folder中所有以.xlsx结尾的文件路径
        all_files = [os.path.join(data_folder, f) for f in os.listdir(data_folder) if f.endswith('.xlsx')]
        df_list = [pd.read_excel(file, skiprows=[1]) for file in all_files]
    else:
        raise ValueError("数据路径错误，请检查输入的data路径参数是否正确。")
    return pd.concat(df_list, ignore_index=True)

def preprocessor(data):
    rawdata = graphloader(data)

    # 将rawdata['Scode']转换为字符串类型，并在左侧填充0，使长度为6位（不可能有空值）
    rawdata.loc[:, 'Scode'] = rawdata.loc[:, 'Scode'].astype(str).str.zfill(6)
    # 若rawdata['LstScode']非空值第6位字符不是数字字符,则保留前5位字符，否则保留前6位字符
    rawdata.loc[rawdata['LstScode'].notna(), 'LstScode'] = rawdata.loc[rawdata['LstScode'].notna(), 'LstScode'].astype(str).apply(
                                                                            lambda x: 
                                                                               x[:6] if len(x) == 6 and x[5].isdigit() else x[:5])
    # 
    if '全供应链研究' in data:
        # 删除rawdata中Anncdate为空值的行
        rawdata = rawdata.loc[rawdata.loc[:, 'Anncdate'].copy().notna(), :]
        # 将rawdata['Anncdate']转换为datetime类型
        rawdata['Anncdate'] = pd.to_datetime(rawdata.loc[:,'Anncdate'].copy(), errors='coerce')
        # 将rawdata['Anncdate']的年份转换为int类型，并赋值给rawdata['Year']
        rawdata['Year'] = rawdata.loc[:,'Anncdate'].copy().dt.year.astype(int)
    # elif '全供应链研究' not in data:
    #     rawdata['Year'] = rawdata.loc[:,'Year'].copy()

    # 将Suplpa、Custinc、Suplpart、Custincrt，转换为float类型，并将无法转换的异常数据转换为NaN 
    rawdata.iloc[:,-1] = pd.to_numeric(rawdata.iloc[:,-1].copy(), errors='coerce')
    rawdata.iloc[:,-2] = pd.to_numeric(rawdata.iloc[:,-2].copy(), errors='coerce')

    # 将rawdata['Lstrorn']转换为int类型
    # 筛选出Lstrorn列可以转换为数值且等于1的行,并将其转换为int类型
    condition1 = pd.to_numeric(rawdata.loc[:, 'Lstrorn'].copy(), errors='coerce') == 1
    rawdata.loc[condition1, 'Lstrorn'] = rawdata.loc[condition1, 'Lstrorn'].copy().astype(int).astype(str)
    # 筛选出Lstrorn列可以转换为数值且等于0的行,并将其转换为int类型
    condition0 = pd.to_numeric(rawdata.loc[:, 'Lstrorn'].copy(), errors='coerce') == 0
    rawdata.loc[condition0, 'Lstrorn'] = rawdata.loc[condition0, 'Lstrorn'].copy().astype(int).astype(str)
    

    # 切分原始数据
    # 筛选出rawdata['Lstrorn']为'1'的行
    processed1 = rawdata.loc[rawdata.loc[:, 'Lstrorn'].copy() == '1', :].copy()
    # 如果processed1['LstScode']中的第6位字符不是数字字符,则保留前5位字符，否则保留前6位字符
    # processed1['LstScode'] = processed1['LstScode'].copy().apply(lambda x: x[:5] if x[5]!='\d' else x[:6])
    # 筛选出rawdata['Lstrorn']为'0'的行
    processed0 = rawdata.loc[rawdata.loc[:, 'Lstrorn'].copy() == '0', :].copy()
    # 筛选出rawdata['Lstrorn']为'NaN'的行
    processednan = rawdata.loc[rawdata.loc[:, 'Lstrorn'].copy().isnull(), :].copy()
    # 找出未被筛选出来的数据
    processedothers = rawdata.loc[(~rawdata.loc[:, 'Lstrorn'].copy().isin(['1','0']))&(rawdata.loc[:, 'Lstrorn'].copy().notna()), :].copy()
    
    print(f'{data}数据中，Lstrorn为1,0,NaN,其他值的条数是否等于总条数:',
                        rawdata.loc[:, 'Num'].count() == processed1.loc[:, 'Num'].count()
                                                        +processed0.loc[:, 'Num'].count()
                                                        +processednan.loc[:, 'Num'].count()
                                                        +processedothers.loc[:, 'Num'].count())
    return processed1, processed0, processednan, processedothers
# processed1, processed0, processednan, processedothers = preprocessor('供应商名称及采购额')

# ----------------------------------
#           制作图数据集
# ----------------------------------
def graphmaker(data_path, processed_data, year):
    
    sliced_data = processed_data[processed_data['Year'] == year].copy()
    
    # 检查是否有同一个Scode在同一年多次报告供应链的情况
    multi_counts = sliced_data.copy().groupby('Scode')['Year'].count()
    if multi_counts.max() > 1:
        print(f'{year}年，存在同一Scode多次报告供应链的情况的Scode及其报告次数为：', 
                multi_counts[multi_counts > 1])
    # 一般来说，供应链研究数据不会有重复，但保险起见依然检查
    
    if '全供应链研究' not in data_path:
        Arc = sliced_data.iloc[:, [0, -3, -2]].copy()
    elif '全供应链研究' in data_path:
        # 若存在多次报告，则取当年最后一次报告的数据
        latest_Arc = sliced_data.copy().groupby('Scode').apply(lambda x: x.loc[x['Anncdate'].idxmax()]).reset_index(drop=True)
        Arc = latest_Arc.iloc[:, [0, -5, -3]].copy()
    else:
        raise ValueError("数据路径错误，请检查输入的data路径参数是否正确。")
    

    diG = nx.DiGraph()
    for i in range(len(Arc)):
        diG.add_edge(Arc.iloc[i,0],Arc.iloc[i,1],weight=Arc.iloc[i,2])
    return diG

def remove_nan(diG):
    # 删除边权为 NaN 的边
    edges_to_remove = []
    for u, v, attr in diG.edges(data=True):
        w = attr.get("weight", 1.0)
        try:
            if np.isnan(float(w)):
                edges_to_remove.append((u, v))
        except (TypeError, ValueError):
            pass

    if edges_to_remove:
        diG.remove_edges_from(edges_to_remove)
    print(f"删除了 {len(edges_to_remove)} 条 weight 为 NaN 的边")
    return diG

# 处理财务特征
class Concated_Features():
    def __init__(self):
        self.balance_folder = 'data/'+ '资产负债表'
        self.income_folder = 'data/'+ '利润表'
        self.cash_folder = 'data/'+ '现金流量表'

    def feature_preprocessor(feature_folder):
        feature_files = [os.path.join(feature_folder, f) for f in os.listdir(feature_folder) if f.endswith('.csv')]
        
        feature_df = [pd.read_csv(file,skiprows=[1]) for file in feature_files]
        
        feature_df = pd.concat(feature_df, ignore_index=True)
        
        feature_df.loc[:, 'Scode'] = feature_df.loc[:, 'Scode'].astype(str).str.zfill(6)
        
        feature_df['Date'] = pd.to_datetime(feature_df.loc[:,'Date'].copy(), errors='coerce')
        feature_df['Year'] = feature_df.loc[:,'Date'].copy().dt.year.astype(int)
        
        # 统计日期为当年最后一天的数据作为当年财务特征
        feature_df = feature_df.groupby(['Scode', 'Year']).apply(lambda x: x.loc[x['Date'] == x['Date'].max()]).reset_index(drop=True)
        
        return feature_df
    
    def get_concated_features(self):
        balance_df = self.feature_preprocessor(self.balance_folder)
        income_df = self.feature_preprocessor(self.income_folder)
        cash_df = self.feature_preprocessor(self.cash_folder)

        # 将三个DataFrame按照Scode和Year进行合并
        merged_df = pd.merge(balance_df, income_df, on=['Scode', 'Year'], how='inner', suffixes=('_balance', '_income'))
        merged_df = pd.merge(merged_df, cash_df, on=['Scode', 'Year'], how='inner', suffixes=('', '_cash'))
    
        return merged_df

def scnmaker(data_path, SPA1, CIC1, year):
    SupplierNet = remove_nan(graphmaker(data_path, SPA1, year))
    CustomerNet = remove_nan(graphmaker(data_path, CIC1, year).reverse())
    duplicate_edges = set(SupplierNet.edges()) & set(CustomerNet.edges())
   
    # 查看重复的边，以及其在SupplierNet和CustomerNet中的权重
    print(f'{year}年，重复的边数为：',len(duplicate_edges),'\n')
    print('重复边的权重分别为：\n')
    for edge in duplicate_edges:
        print(edge,SupplierNet.edges[edge]['weight'])
        print(edge,CustomerNet.edges[edge]['weight'],'\n\n')

    composeNet = nx.compose(SupplierNet,CustomerNet)
    # composeNet.nodes.
    return composeNet
