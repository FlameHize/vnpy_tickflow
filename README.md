# VeighNa框架的TickFlow数据服务接口

<p align="center">
  <img src ="https://vnpy.oss-cn-shanghai.aliyuncs.com/vnpy-logo.png"/>
</p>

<p align="center">
    <img src ="https://img.shields.io/badge/version-3.9.2.0-blueviolet.svg"/>
    <img src ="https://img.shields.io/badge/platform-windows|linux|macos-yellow.svg"/>
    <img src ="https://img.shields.io/badge/python-3.7|3.8|3.9|3.10-blue.svg"/>
    <img src ="https://img.shields.io/github/license/vnpy/vnpy.svg?color=orange"/>
</p>

## 说明

基于TickFlow开发，支持以下金融市场的K线数据：

* 股票：
  * SSE：上海证券交易所
  * SZSE：深圳证券交易所
  * BSE: 北京证券交易所
  * SEHK: 香港联合交易所
  * NYSE: 纽约证券交易所
  * NASDAQ: 纳斯达克交易所
  * AMEX: 美国证券交易所
  
## 数据使用事项

1. 仅支持日线级别数据，hour/minute/tick级别不支持

## 安装

安装环境推荐基于3.0.0版本以上的【[**VeighNa Studio**](https://www.vnpy.com)】。

直接使用pip命令：

```
pip install vnpy_tickflow
```


或者下载源代码后，解压后在cmd中运行：

```
pip install .
```


## 使用

在VeighNa中使用TickFlow时，需要在全局配置中填写以下字段信息：

|名称|含义|必填|举例|
|---------|----|---|---|
|datafeed.name|名称|是|tickflow|
|datafeed.username|用户名|否|token|
|datafeed.password|密码|否|token|