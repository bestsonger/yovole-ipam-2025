#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
IP地址分配管理工具
功能：
1. 为核心汇聚交换机分配互联IP（/30）
2. 为业务网络分配IP，支持路由模式和网关模式
"""

import ipaddress
import re
import os
from datetime import datetime

# 初始IP地址池
CONNECT_POOL = ipaddress.IPv4Network('192.168.100.0/24')
BUSINESS_POOL = ipaddress.IPv4Network('172.16.100.0/24')

# 模拟已分配的IP记录
allocated_ips = {
    'connect': [],  # 存储已分配的互联IP网段
    'business': []  # 存储已分配的业务IP网段
}

# 模拟已占用的IP地址
occupied_ips = set()

# 模拟预留的IP地址
reserved_ips = set()


def load_records():
    """加载IP分配记录（模拟功能）"""
    print("[INFO] 正在加载IP分配记录...")
    # 实际应用中，这里应该从数据库或文件中加载记录
    # 现在仅作模拟
    pass


def save_records():
    """保存IP分配记录（模拟功能）"""
    print("[INFO] 正在保存IP分配记录...")
    # 实际应用中，这里应该保存到数据库或文件
    pass


def allocate_connect_ips(pair_count):
    """
    分配互联IP地址
    :param pair_count: 需要分配的互联IP对数量
    :return: 分配的IP网段列表
    """
    allocated = []
    available_subnets = list(CONNECT_POOL.subnets(new_prefix=30))
    
    # 过滤掉已分配的子网
    for subnet in allocated_ips['connect']:
        if subnet in available_subnets:
            available_subnets.remove(subnet)
    
    if len(available_subnets) < pair_count:
        print(f"[ERROR] 可用互联IP网段不足，仅有{len(available_subnets)}个，需要{pair_count}个")
        return None
    
    # 分配前N个子网
    for i in range(pair_count):
        subnet = available_subnets[i]
        allocated.append(subnet)
        allocated_ips['connect'].append(subnet)
        
        # 记录第一个可用IP为网关
        gateway = list(subnet.hosts())[0]
        
        print(f"互联IP对 {i+1}: {subnet}")
    
    return allocated


def calculate_cidr(ip_count):
    """
    根据IP数量计算合适的CIDR
    :param ip_count: 需要的IP数量
    :return: CIDR前缀长度或前缀列表（对于组合分配）
    """
    # 定义标准网段映射（CIDR前缀 -> 可用IP数量），按IP数量从大到小排序
    prefix_to_ips = {
        24: 256,  # /24 提供256个IP
        25: 128,  # /25 提供128个IP
        26: 64,   # /26 提供64个IP
        27: 32,   # /27 提供32个IP
        28: 16,   # /28 提供16个IP
        29: 8,    # /29 提供8个IP
        30: 4,    # /30 提供4个IP
        31: 2,    # /31 提供2个IP
        32: 1     # /32 提供1个IP
    }
    
    # 检查是否正好是标准数量
    for prefix, ips in prefix_to_ips.items():
        if ip_count == ips:
            return prefix
    
    # 对于其他数量，实现从大到小组合分配
    remaining = ip_count
    cidr_list = []
    
    # 按照IP数量从大到小排序前缀
    sorted_prefixes = sorted(prefix_to_ips.items(), key=lambda x: x[1], reverse=True)
    
    # 从大到小尝试分配
    for prefix, ips in sorted_prefixes:
        # 只有当这个网段的IP数量小于等于剩余需要的IP数量时才考虑
        if ips <= remaining:
            # 计算需要多少个这样的网段
            count = remaining // ips
            if count > 0:
                # 添加相应数量的CIDR前缀
                cidr_list.extend([prefix] * count)
                remaining = remaining % ips
                if remaining == 0:
                    break
    
    # 确保所有剩余的IP都被分配为/32
    if remaining > 0:
        cidr_list.extend([32] * remaining)
    
    return cidr_list if len(cidr_list) > 1 else cidr_list[0]


def allocate_business_ips_route_mode(ip_count):
    """
    路由模式分配业务IP
    :param ip_count: 需要的IP数量
    :return: 分配的网段列表
    """
    allocated_subnets = []
    remaining_ips_needed = ip_count
    
    # 路由模式特定的网段映射规则
    # {需要的IP数量: CIDR前缀}
    ip_to_prefix = {
        1: 32,    # 1个IP -> /32
        2: 31,    # 2个IP -> /31
        4: 30,    # 4个IP -> /30
        8: 29,    # 8个IP -> /29
        16: 28,   # 16个IP -> /28
        32: 27,   # 32个IP -> /27
        64: 26,   # 64个IP -> /26
        128: 25,  # 128个IP -> /25
        256: 24   # 256个IP -> /24
    }
    
    # 前缀到IP数量的映射
    prefix_to_ips = {
        32: 1,    # /32 提供1个IP
        31: 2,    # /31 提供2个IP
        30: 4,    # /30 提供4个IP
        29: 8,    # /29 提供8个IP
        28: 16,   # /28 提供16个IP
        27: 32,   # /27 提供32个IP
        26: 64,   # /26 提供64个IP
        25: 128,  # /25 提供128个IP
        24: 256   # /24 提供256个IP
    }
    
    print(f"[路由模式] 需要分配 {remaining_ips_needed} 个IP")
    # 路由模式直接分配新网段
    
    # 需要分配的前缀列表
    required_prefixes = []
    
    # 检查是否是标准数量
    if remaining_ips_needed in ip_to_prefix:
        # 正好是标准数量，直接使用对应的前缀
        required_prefixes = [ip_to_prefix[remaining_ips_needed]]
    else:
        # 对于其他数量，实现从大到小组合分配
        print("[路由模式] 非标准数量，使用组合分配策略...")
        remaining = remaining_ips_needed
        
        # 按照IP数量从大到小排序前缀
        sorted_prefixes = sorted(prefix_to_ips.items(), key=lambda x: x[1], reverse=True)
        
        # 从大到小尝试分配
        for prefix, ips in sorted_prefixes:
            # 只有当这个网段的IP数量小于等于剩余需要的IP数量时才考虑
            if ips <= remaining:
                # 计算需要多少个这样的网段
                count = remaining // ips
                if count > 0:
                    # 添加相应数量的CIDR前缀
                    required_prefixes.extend([prefix] * count)
                    remaining = remaining % ips
                    if remaining == 0:
                        break
        
        # 确保所有剩余的IP都被分配为/32
        if remaining > 0:
            required_prefixes.extend([32] * remaining)
    
    # 分配所需的每个前缀
    for prefix in required_prefixes:
        print(f"[路由模式] 需要分配 /{prefix} 网段（提供 {prefix_to_ips[prefix]} 个IP）")
        
        # 获取所有可能的子网
        all_subnets = list(BUSINESS_POOL.subnets(new_prefix=prefix))
        
        # 过滤掉与已分配网段有重叠的子网
        available_subnets = []
        for subnet in all_subnets:
            overlap = False
            for allocated in allocated_ips['business']:
                # 检查allocated的类型，只对IPv4Network对象调用overlaps方法
                if isinstance(allocated, ipaddress.IPv4Network):
                    if subnet.overlaps(allocated):
                        overlap = True
                        break
                elif isinstance(allocated, ipaddress.IPv4Address):
                    # 对于单独的IP地址，检查它是否在当前子网内
                    if allocated in subnet:
                        overlap = True
                        break
            if not overlap:
                available_subnets.append(subnet)
        
        if not available_subnets:
            print(f"[ERROR] 没有可用的 /{prefix} 网段")
            return None
        
        # 分配第一个可用子网
        new_subnet = available_subnets[0]
        allocated_subnets.append(new_subnet)
        allocated_ips['business'].append(new_subnet)
        print(f"  新分配网段: {new_subnet}")
    
    # 显示最终分配结果
    print(f"\n路由模式分配结果:")
    for i, subnet in enumerate(allocated_subnets, 1):
        print(f"  {i}. 网段: {subnet}")
        print(f"     地址范围: {subnet.network_address} - {subnet.broadcast_address}")
    
    return allocated_subnets


def is_ip_available(ip):
    """
    检查IP是否可用（模拟功能）
    :param ip: 要检查的IP地址
    :return: 是否可用
    """
    # 模拟ping检测
    print(f"[模拟] 正在ping {ip}...")
    # 模拟ARP检查
    print(f"[模拟] 正在检查ARP表...")
    
    # 检查是否在已占用列表
    if ip in occupied_ips:
        print(f"[WARN] IP {ip} 在已占用记录中")
        confirm = input("是否强制分配？(y/n): ")
        return confirm.lower() == 'y'
    
    # 检查是否在预留列表
    if ip in reserved_ips:
        print(f"[ERROR] IP {ip} 已被预留，无法分配")
        return False
    
    return True


def allocate_business_ips_gateway_mode(ip_count):
    """
    网关模式分配业务IP
    :param ip_count: 需要的IP数量
    :return: 分配的IP地址列表
    """
    print(f"[网关模式] 尝试分配 {ip_count} 个IP地址")
    allocated_ips_list = []
    remaining_count = ip_count
    
    # 优先从已划分的网关模式网段中查找空闲IP
    print("[网关模式] 优先从已划分的网关模式网段查找空闲IP...")
    
    # 收集所有可能是网关模式的网段
    # 网关模式网段特点：存在网段对象，并且该网段中有单独分配的IP地址
    gateway_mode_segments = []
    
    # 首先收集所有网段对象
    all_segments = [alloc for alloc in allocated_ips['business'] if isinstance(alloc, ipaddress.IPv4Network)]
    
    # 判断哪些网段是网关模式的（有单独的IP分配记录）
    for segment in all_segments:
        # 检查该网段中是否有单独分配的IP地址
        has_individual_ips = False
        for allocation in allocated_ips['business']:
            if isinstance(allocation, ipaddress.IPv4Address) and allocation in segment:
                has_individual_ips = True
                break
        
        # 如果网段中有单独的IP分配记录，则认为是网关模式网段
        if has_individual_ips:
            gateway_mode_segments.append(segment)
    
    # 检查网关模式网段中的空闲IP
    total_free_ips = 0
    free_ips = []
    
    for segment in gateway_mode_segments:
        # 获取子网中的所有主机地址
        hosts = list(segment.hosts())
        gateway = hosts[0]  # 网关为第一个IP
        
        # 计算该网段中所有可能的IP（排除网关）
        for host in hosts[1:]:  # 跳过网关
            # 检查IP是否已被分配
            is_allocated = False
            for allocation in allocated_ips['business']:
                if isinstance(allocation, ipaddress.IPv4Address) and host == allocation:
                    is_allocated = True
                    break
            
            if not is_allocated:
                free_ips.append(host)
                total_free_ips += 1
    
    print(f"[网关模式] 在网关模式网段中找到 {total_free_ips} 个空闲IP")
    
    # 如果空闲IP足够，直接分配
    if total_free_ips >= remaining_count:
        print(f"[网关模式] 在已划分网段中找到足够的空闲IP（{total_free_ips}个），直接分配")
        # 记录分配的IP
        for i in range(min(remaining_count, total_free_ips)):
            ip = free_ips[i]
            allocated_ips_list.append(ip)
            allocated_ips['business'].append(ip)
            print(f"  从已有网段分配IP: {ip}")
        remaining_count = 0
    
    # 如果空闲IP不足，需要新开网段
    if remaining_count > 0:
        print(f"[网关模式] 已划分网段中空闲IP不足（仅{total_free_ips}个），需要新开网段分配 {remaining_count} 个IP")
        
        # 计算在网关模式下需要的网段大小（考虑3个保留IP）
        required_ips = remaining_count + 3  # 网络地址、广播地址、网关地址
        print(f"[网关模式] 需要至少 {required_ips} 个IP地址（包括3个保留IP）")
        
        # 定义网段映射规则：{x值: CIDR前缀}
        # 规则：业务IP数量 + 3 <= x 时，选择对应的CIDR前缀
        x_to_prefix = {
            4: 30,   # 业务IP+3 <= 4 时，选择 /30
            8: 29,   # 业务IP+3 <= 8 时，选择 /29
            16: 28,  # 业务IP+3 <= 16 时，选择 /28
            32: 27,  # 业务IP+3 <= 32 时，选择 /27
            64: 26,  # 业务IP+3 <= 64 时，选择 /26
            128: 25, # 业务IP+3 <= 128 时，选择 /25
            256: 24  # 业务IP+3 <= 256 时，选择 /24
        }
        
        # 前缀到IP数量的映射
        prefix_to_ips = {
            30: 4,    # /30 提供4个IP
            29: 8,    # /29 提供8个IP
            28: 16,   # /28 提供16个IP
            27: 32,   # /27 提供32个IP
            26: 64,   # /26 提供64个IP
            25: 128,  # /25 提供128个IP
            24: 256   # /24 提供256个IP
        }
        
        selected_prefix = None
        # 按照x值从小到大排序，找到满足条件的最小x对应的前缀
        # 规则：业务IP+3 <= x时选择对应网段，否则选择更大一级
        sorted_x_values = sorted(x_to_prefix.keys())
        for x_value in sorted_x_values:
            if required_ips <= x_value:  # required_ips = 业务IP数量 + 3
                selected_prefix = x_to_prefix[x_value]
                break
        
        # 如果没有找到合适的前缀（超出256），使用/24
        if selected_prefix is None:
            selected_prefix = 24
        
        network_size = prefix_to_ips[selected_prefix]
        usable_ips = network_size - 3  # 网关模式下实际可用IP数
        print(f"[网关模式] 选择网段前缀 /{selected_prefix}，网段大小 {network_size} 个IP，可用IP {usable_ips} 个（业务IP+3={required_ips} <= {network_size}）")
        
        # 如果没有找到合适的前缀，使用最小的/27
        if selected_prefix is None:
            selected_prefix = 27
            print(f"[网关模式] 未找到理想网段，使用最小的/27网段")
        
        # 寻找合适的网段
        # 获取所有可能的子网
        all_subnets = list(BUSINESS_POOL.subnets(new_prefix=selected_prefix))
        
        # 过滤掉已分配的网段
        available_subnets = []
        for subnet in all_subnets:
            # 检查是否与任何已分配的网段重叠
            overlap = False
            for allocated in allocated_ips['business']:
                if isinstance(allocated, ipaddress.IPv4Network) and subnet.overlaps(allocated):
                    overlap = True
                    break
                elif isinstance(allocated, ipaddress.IPv4Address) and allocated in subnet:
                    overlap = True
                    break
            
            if not overlap:
                available_subnets.append(subnet)
        
        if not available_subnets:
            print("[网关模式] 没有找到可用的网段")
            return None
        
        # 选择第一个可用的网段
        selected_subnet = available_subnets[0]
        print(f"[网关模式] 选择网段: {selected_subnet}")
        
        # 记录分配的网段
        allocated_ips['business'].append(selected_subnet)
        
        # 分配IP地址（跳过网关地址）
        hosts = list(selected_subnet.hosts())
        gateway = hosts[0]
        print(f"[网关模式] 网段信息 - 网关地址: {gateway}")
        
        # 从新子网中分配IP
        allocated_from_new_subnet = 0
        for host in hosts[1:]:  # 跳过网关
            if remaining_count <= 0:
                break
            
            # 模拟IP可用性检查
            print(f"[模拟] 正在ping {host}...")
            print(f"[模拟] 正在检查ARP表...")
            
            allocated_ips_list.append(host)
            allocated_ips['business'].append(host)
            remaining_count -= 1
            allocated_from_new_subnet += 1
            print(f"  从新网段分配IP: {host}")
        
        print(f"从新网段成功分配 {allocated_from_new_subnet} 个IP")
    
    # 显示分配结果
    if allocated_ips_list:
        print(f"\n网关模式分配结果:")
        print(f"成功分配 {len(allocated_ips_list)} 个IP地址:")
        for i, ip in enumerate(allocated_ips_list, 1):
            print(f"  {i}. {ip}")
    else:
        print("[ERROR] 无法分配所需的IP地址")
    
    return allocated_ips_list


def clear_allocation_records():
    """清除IP分配记录"""
    print("\n清除分配记录选项:")
    print("1. 清除互联IP分配记录")
    print("2. 清除业务IP分配记录")
    print("3. 清除所有分配记录")
    print("4. 取消")
    
    sub_choice = input("请输入选择 (1-4): ")
    
    if sub_choice == '1':
        confirm = input("确认清除所有互联IP分配记录吗？(y/n): ")
        if confirm.lower() == 'y':
            allocated_ips['connect'] = []
            print("互联IP分配记录已清除")
            save_records()
        else:
            print("操作已取消")
    
    elif sub_choice == '2':
        confirm = input("确认清除所有业务IP分配记录吗？(y/n): ")
        if confirm.lower() == 'y':
            allocated_ips['business'] = []
            print("业务IP分配记录已清除")
            save_records()
        else:
            print("操作已取消")
    
    elif sub_choice == '3':
        confirm = input("确认清除所有分配记录吗？(y/n): ")
        if confirm.lower() == 'y':
            allocated_ips['connect'] = []
            allocated_ips['business'] = []
            print("所有分配记录已清除")
            save_records()
        else:
            print("操作已取消")
    
    elif sub_choice == '4':
        print("操作已取消")
    
    else:
        print("无效的选择")


def main():
    """主函数"""
    print("=" * 60)
    print("欢迎使用IP地址分配管理工具")
    print("=" * 60)
    
    load_records()
    
    while True:
        print("\n请选择操作:")
        print("1. 分配互联IP")
        print("2. 分配业务IP")
        print("3. 查看已分配记录")
        print("4. 退出")
        print("5. 清除分配记录")
        
        choice = input("请输入选择 (1-5): ")
        
        if choice == '1':
            # 分配互联IP
            try:
                pair_count = int(input("请输入需要分配的互联IP对数量: "))
                if pair_count <= 0:
                    print("[ERROR] 数量必须大于0")
                    continue
                
                allocate_connect_ips(pair_count)
                save_records()
                
            except ValueError:
                print("[ERROR] 请输入有效的数字")
        
        elif choice == '2':
            # 分配业务IP
            try:
                ip_count = int(input("请输入需要分配的业务IP数量: "))
                if ip_count <= 0:
                    print("[ERROR] 数量必须大于0")
                    continue
                
                mode = input("请选择模式 (0=网关模式, 1=路由模式): ")
                if mode not in ['0', '1']:
                    print("[ERROR] 请输入0或1")
                    continue
                
                if mode == '1':
                    allocate_business_ips_route_mode(ip_count)
                else:
                    allocate_business_ips_gateway_mode(ip_count)
                
                save_records()
                
            except ValueError:
                print("[ERROR] 请输入有效的数字")
        
        elif choice == '3':
            # 查看已分配记录
            print("\n已分配的互联IP网段:")
            if allocated_ips['connect']:
                for i, subnet in enumerate(allocated_ips['connect'], 1):
                    print(f"  {i}. {subnet}")
            else:
                print("  暂无记录")
            
            print("\n已分配的业务IP网段:")
            if allocated_ips['business']:
                for i, subnet in enumerate(allocated_ips['business'], 1):
                    print(f"  {i}. {subnet}")
            else:
                print("  暂无记录")
        
        elif choice == '4':
            # 退出
            print("\n感谢使用IP地址分配管理工具，再见！")
            break
        
        elif choice == '5':
            # 清除分配记录
            clear_allocation_records()
        
        else:
            print("[ERROR] 无效的选择，请重新输入")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
    except Exception as e:
        print(f"\n[ERROR] 程序发生错误: {str(e)}")